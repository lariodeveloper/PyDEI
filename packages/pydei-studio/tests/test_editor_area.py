"""EditorArea flows with a fake Monaco bridge (spec 2026-12-13-tabbed-editor)."""

import asyncio
import json
import time
from concurrent.futures import Future
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.designer import compile_query, search_project
from pydei.studio import editor_area
from pydei.studio.breakpoints import Breakpoints
from pydei.studio.editor_area import EditorArea
from pydei.studio.lsp import ServerStopped


class FakeEditor:
    def __init__(self) -> None:
        self.docs: dict[str, str] = {}
        self.markers: list[tuple] = []
        self.answers: list[tuple] = []
        self.revealed: list[tuple] = []
        self.breaks: dict[str, list[int] | None] = {}
        self.toggles = 0
        self.announced: list[str] = []
        self.position = None

    async def open_document(self, uri, text, language, read_only=False):
        self.docs[uri] = text

    async def replace_text(self, uri, text):
        self.docs[uri] = text

    async def get_text(self, uri):
        return self.docs.get(uri)

    async def mark_saved(self, uri): ...
    async def show_document(self, uri): ...
    async def close_document(self, uri):
        self.docs.pop(uri, None)

    async def set_markers(self, uri, markers):
        self.markers.append((uri, markers))

    async def rename_document(self, old_uri, new_uri, language):
        self.docs[new_uri] = self.docs.pop(old_uri)

    async def reveal(self, uri, line, column, length):
        self.revealed.append((uri, line, column, length))

    async def set_breakpoints(self, uri, lines):
        self.breaks[uri] = lines

    async def toggle_breakpoint(self):
        self.toggles += 1

    async def get_position(self):
        return self.position

    async def announce(self, text):
        self.announced.append(text)

    async def answer(self, id, result):
        self.answers.append((id, result))


class FakeLsp:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def __getattr__(self, name):
        return lambda *args: self.calls.append((name, *args))


def _area() -> tuple[EditorArea, list]:
    shown: list = []
    page = SimpleNamespace(
        theme_mode=ft.ThemeMode.LIGHT, platform_brightness=None, show_dialog=shown.append
    )
    area = EditorArea(page)
    area.editor = FakeEditor()
    return area, shown


def test_save_after_failed_reload_still_asks(tmp_path, monkeypatch):
    """Review Important 1: a failed reload must not make a later save overwrite silently."""
    asked: list = []

    async def choose(page, title, message, options):
        asked.append(title)
        return 2  # Cancel

    monkeypatch.setattr(editor_area, "choose", choose)
    path = tmp_path / "a.py"
    path.write_text("x = 1\n", encoding="utf-8", newline="\n")

    async def flow():
        area, shown = _area()
        await area.open(path)
        path.write_bytes(b"caf\xe9 = 1\n" * 3)  # now Latin-1, different size
        await area.check_disk()
        assert shown  # the user saw why it could not reload
        area.tabs.set_dirty(path, True)
        assert await area.save() is False
        return asked

    assert asyncio.run(flow())
    assert path.read_bytes() == b"caf\xe9 = 1\n" * 3


def test_save_all_does_not_recreate_clean_deleted_tab(tmp_path):
    """Review Important 2: Run/close must not bring back a file deleted outside the Studio."""
    path = tmp_path / "a.py"
    path.write_text("x = 1\n", encoding="utf-8", newline="\n")

    async def flow():
        area, _ = _area()
        await area.open(path)
        path.unlink()
        await area.check_disk()
        assert area.tabs.active.deleted
        return await area.save_all()

    assert asyncio.run(flow()) is True
    assert not path.exists()


def test_form_file_opens_read_only(tmp_path):
    """Review (task 7) Important 1: a search hit in a .pydeiform must not open it for editing."""
    path = tmp_path / "main.pydeiform"
    path.write_text("{}\n", encoding="utf-8", newline="\n")

    async def flow():
        area, _ = _area()
        await area.open(path)
        return area.tabs.active.read_only

    assert asyncio.run(flow()) is True


# Language server (spec 2026-12-13-language-server-client)


def _lsp_area():
    area, _ = _area()
    area.lsp = FakeLsp()
    return area, area.lsp.calls


def _write(path, text="x = 1\n"):
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_lsp_follows_python_tabs(tmp_path):
    path = _write(tmp_path / "a.py")
    uri = path.as_uri()
    changes = [
        {
            "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 0}},
            "text": "#",
        }
    ]

    async def flow():
        area, calls = _lsp_area()
        await area.open(path, preview=False)
        area._on_edit(SimpleNamespace(data=json.dumps({"uri": uri, "changes": changes})))
        area.tabs.set_dirty(path, True)
        assert await area.save()
        assert await area.close(area.tabs.active)
        return calls

    assert asyncio.run(flow()) == [
        ("open", uri, "x = 1\n"),
        ("change", uri, changes),
        ("save", uri),
        ("close", uri),
    ]


def test_lsp_ignores_non_python(tmp_path):
    path = _write(tmp_path / "notes.txt")

    async def flow():
        area, calls = _lsp_area()
        await area.open(path)  # never opened there, so the server ignores its edits
        area.tabs.set_dirty(path, True)
        await area.save()
        await area.close(area.tabs.active)
        return calls

    assert asyncio.run(flow()) == []


def test_lsp_preview_replacement_closes(tmp_path):
    a, b = _write(tmp_path / "a.py"), _write(tmp_path / "b.py")

    async def flow():
        area, calls = _lsp_area()
        await area.open(a)
        await area.open(b)  # replaces the preview tab of a
        return calls

    assert asyncio.run(flow()) == [
        ("open", a.as_uri(), "x = 1\n"),
        ("close", a.as_uri()),
        ("open", b.as_uri(), "x = 1\n"),
    ]


def test_lsp_rename_and_delete(tmp_path):
    a = _write(tmp_path / "a.py")
    b, txt, back = tmp_path / "b.py", tmp_path / "b.txt", tmp_path / "c.py"

    async def flow():
        area, calls = _lsp_area()
        await area.open(a, preview=False)
        await area.renamed(a, b)
        await area.renamed(b, txt)
        await area.renamed(txt, back)
        await area.deleted([back])
        return calls

    assert asyncio.run(flow()) == [
        ("open", a.as_uri(), "x = 1\n"),
        ("rename", a.as_uri(), b.as_uri()),
        ("close", b.as_uri()),
        ("open", back.as_uri(), "x = 1\n"),
        ("close", back.as_uri()),
    ]


def test_lsp_none_is_fine(tmp_path):
    path = _write(tmp_path / "a.py")

    async def flow():
        area, _ = _area()
        await area.open(path)
        area._on_edit(SimpleNamespace(data=json.dumps({"uri": path.as_uri(), "changes": []})))
        await area.renamed(path, tmp_path / "b.py")
        await area.deleted([tmp_path / "b.py"])
        return area.tabs.tabs

    assert asyncio.run(flow()) == []


def test_lsp_edit_with_the_old_uri_during_a_rename_is_kept(tmp_path):
    """Final review Important 4: an edit sent before Monaco saw the rename must still arrive."""
    a = _write(tmp_path / "a.py")

    async def flow():
        area, calls = _lsp_area()
        await area.open(a, preview=False)
        area.tabs.rename(a, tmp_path / "b.py")  # what renamed() does before awaiting the editor
        area._on_edit(SimpleNamespace(data=json.dumps({"uri": a.as_uri(), "changes": []})))
        return calls

    assert asyncio.run(flow())[-1] == ("change", a.as_uri(), [])


# Diagnostics (spec 2026-12-13-diagnostics)


def _diag(line, severity, message="m"):
    r = {"start": {"line": line, "character": 0}, "end": {"line": line, "character": 1}}
    return {"range": r, "severity": severity, "message": message}


def _texts(control) -> list:
    """Every ft.Text inside a tab chip."""
    found, todo = [], [control]
    while todo:
        c = todo.pop()
        if isinstance(c, ft.Text):
            found.append(c)
        for name in ("content", "controls"):
            child = getattr(c, name, None)
            if isinstance(child, list):
                todo.extend(child)
            elif child is not None:
                todo.append(child)
    return found


def _diag_area():
    area, _ = _area()
    changed: list = []
    area.on_problems = lambda: changed.append(True)
    return area, changed


def test_diagnostics_mark_and_count(tmp_path):
    path = _write(tmp_path / "a.py")
    uri = path.as_uri()
    found = [_diag(0, 1), _diag(1, 2)]

    async def flow():
        area, changed = _diag_area()
        await area.open(path)
        await area.show_diagnostics(uri, found)
        return area, changed

    area, changed = asyncio.run(flow())
    assert area.editor.markers == [(uri, found)]
    assert area.problems.counts(uri) == (1, 1)
    assert changed == [True]
    count = [t for t in _texts(area._bar.controls[0]) if t.value == "2"]
    assert count and count[0].color == ft.Colors.ERROR


def test_diagnostics_warnings_only_use_the_warning_color(tmp_path):
    path = _write(tmp_path / "a.py")

    async def flow():
        area, _ = _diag_area()
        await area.open(path)
        await area.show_diagnostics(path.as_uri(), [_diag(0, 2)])
        return area

    area = asyncio.run(flow())
    count = [t for t in _texts(area._bar.controls[0]) if t.value == "1"]
    assert count and count[0].color == ft.Colors.SECONDARY


def test_diagnostics_for_closed_tab_are_ignored(tmp_path):
    async def flow():
        area, changed = _diag_area()
        await area.show_diagnostics((tmp_path / "x.py").as_uri(), [_diag(0, 1)])
        return area, changed

    area, changed = asyncio.run(flow())
    assert area.editor.markers == [] and area.problems.all() == [] and changed == []


def test_close_and_delete_clear_problems(tmp_path):
    a, b = _write(tmp_path / "a.py"), _write(tmp_path / "b.py")

    async def flow():
        area, changed = _diag_area()
        await area.open(a, preview=False)
        await area.open(b, preview=False)
        await area.show_diagnostics(a.as_uri(), [_diag(0, 1)])
        await area.show_diagnostics(b.as_uri(), [_diag(0, 1)])
        changed.clear()
        await area.close(area.tabs.find(a))
        assert area.problems.of(a.as_uri()) == [] and changed
        changed.clear()
        await area.deleted([b])
        assert area.problems.all() == [] and changed

    asyncio.run(flow())


def test_rename_clears_old_uri(tmp_path):
    a = _write(tmp_path / "a.py")

    async def flow():
        area, _ = _diag_area()
        await area.open(a, preview=False)
        await area.show_diagnostics(a.as_uri(), [_diag(0, 1)])
        await area.renamed(a, tmp_path / "b.py")
        return area

    assert asyncio.run(flow()).problems.of(a.as_uri()) == []


def test_reset_clears_everything(tmp_path):
    a, b = _write(tmp_path / "a.py"), _write(tmp_path / "b.py")

    async def flow():
        area, changed = _diag_area()
        await area.open(a, preview=False)
        await area.open(b, preview=False)
        await area.show_diagnostics(a.as_uri(), [_diag(0, 1)])
        await area.show_diagnostics(b.as_uri(), [_diag(0, 2)])
        area.editor.markers.clear()
        changed.clear()
        await area.clear_diagnostics()
        return area, changed

    area, changed = asyncio.run(flow())
    assert sorted(area.editor.markers) == sorted([(a.as_uri(), []), (b.as_uri(), [])])
    assert area.problems.all() == [] and changed == [True]


def test_news_during_the_reset_stay(tmp_path):
    a, b = _write(tmp_path / "a.py"), _write(tmp_path / "b.py")

    async def flow():
        area, _ = _diag_area()
        for path in (a, b):
            await area.open(path, preview=False)
            await area.show_diagnostics(path.as_uri(), [_diag(0, 1)])
        area.editor.markers.clear()
        set_markers = area.editor.set_markers

        async def slow(uri, diagnostics):
            await set_markers(uri, diagnostics)
            if uri == a.as_uri() and not diagnostics:  # the new server talks about b now
                await area.show_diagnostics(b.as_uri(), [_diag(0, 2)])

        area.editor.set_markers = slow
        await area.clear_diagnostics()
        return area

    area = asyncio.run(flow())
    assert area.editor.markers[-1] == (b.as_uri(), [_diag(0, 2)])
    assert len(area.problems.of(b.as_uri())) == 1


def test_rename_away_from_python_removes_markers(tmp_path):
    """Final review Important 1: the Monaco model (and its markers) survives a rename."""
    a, txt = _write(tmp_path / "a.py"), tmp_path / "a.txt"

    async def flow():
        area, changed = _diag_area()
        await area.open(a, preview=False)
        await area.show_diagnostics(a.as_uri(), [_diag(0, 1)])
        area.editor.markers.clear()
        changed.clear()
        await area.renamed(a, txt)
        return area, changed

    area, changed = asyncio.run(flow())
    assert area.editor.markers == [(txt.as_uri(), [])]
    assert area.problems.all() == [] and changed == [True]


# Completion (spec 2026-12-14-autocomplete)


class CompletingLsp(FakeLsp):
    def __init__(self, result=None, error=None) -> None:
        super().__init__()
        self.requests: list[tuple] = []
        self.result, self.error = result, error

    def request(self, method, params):
        self.requests.append((method, params))
        future: Future = Future()
        if self.error is not None:
            future.set_exception(self.error)
        elif self.result is not None:
            future.set_result(self.result)
        return future  # None: never answered


def _event(**data):
    return SimpleNamespace(data=json.dumps(data))


async def _completing(tmp_path, name="a.py", **lsp):
    area, _ = _area()
    area.lsp = CompletingLsp(**lsp)
    path = _write(tmp_path / name)
    await area.open(path, preview=False)
    return area, path.as_uri()


ITEMS = [
    {"label": "status", "kind": 6, "filterText": "status"},
    {"label": "name", "kind": 6, "filterText": "name"},
]


def test_complete_answers_the_items(tmp_path):
    async def flow():
        area, uri = await _completing(tmp_path, result=ITEMS)
        await area._on_complete(_event(id=1, uri=uri, line=2, character=5))
        return area, uri

    area, uri = asyncio.run(flow())
    assert area.editor.answers == [(1, ITEMS)]
    params = {"textDocument": {"uri": uri}, "position": {"line": 2, "character": 5}}
    assert area.lsp.requests == [("textDocument/completion", params)]


def test_complete_list_becomes_items(tmp_path):
    async def flow():
        area, uri = await _completing(tmp_path, result={"isIncomplete": False, "items": ITEMS})
        await area._on_complete(_event(id=1, uri=uri, line=0, character=0))
        return area

    assert asyncio.run(flow()).editor.answers == [(1, ITEMS)]


def test_complete_filters_by_name_only(tmp_path):
    """Else the list matches a call typed in full, stays open and swallows the Enter after it."""
    items = [{"label": "clear_notes()"}, {"label": "add(a, b)", "filterText": "sum"}]

    async def flow():
        area, uri = await _completing(tmp_path, result=items)
        await area._on_complete(_event(id=1, uri=uri, line=0, character=0))
        return area

    ((_, answer),) = asyncio.run(flow()).editor.answers
    assert [i["filterText"] for i in answer] == ["clear_notes", "sum"]


def test_complete_non_python_or_unknown_answers_empty(tmp_path):
    async def flow():
        area, md = await _completing(tmp_path, "notes.md", result=ITEMS)
        await area._on_complete(_event(id=1, uri=md, line=0, character=0))
        await area._on_complete(_event(id=2, uri=(tmp_path / "x.py").as_uri(), line=0, character=0))
        py = _write(tmp_path / "a.py")
        await area.open(py, preview=False)
        lsp, area.lsp = area.lsp, None
        await area._on_complete(_event(id=3, uri=py.as_uri(), line=0, character=0))
        return area, lsp

    area, lsp = asyncio.run(flow())
    assert area.editor.answers == [(1, []), (2, []), (3, [])]
    assert lsp.requests == []


def test_complete_timeout_answers_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(editor_area, "COMPLETION_TIMEOUT", 0.05)

    async def flow():
        area, uri = await _completing(tmp_path)  # never answered
        await area._on_complete(_event(id=1, uri=uri, line=0, character=0))
        return area

    assert asyncio.run(flow()).editor.answers == [(1, [])]


def test_complete_server_stopped_answers_empty(tmp_path):
    async def flow():
        area, uri = await _completing(tmp_path, error=ServerStopped())
        began = time.monotonic()
        await area._on_complete(_event(id=1, uri=uri, line=0, character=0))
        return area, time.monotonic() - began

    area, took = asyncio.run(flow())
    assert area.editor.answers == [(1, [])]
    assert took < 1


def test_resolve_answers_resolved_or_original(tmp_path):
    item = {"label": "status"}
    resolved = {"label": "status", "detail": "Label"}

    async def flow():
        area, _ = await _completing(tmp_path, result=resolved)
        await area._on_resolve(_event(id=1, item=item))
        area.lsp.result, area.lsp.error = None, RuntimeError("boom")
        await area._on_resolve(_event(id=2, item=item))
        return area

    area = asyncio.run(flow())
    assert area.editor.answers == [(1, resolved), (2, item)]
    assert area.lsp.requests[0] == ("completionItem/resolve", item)


# Go to definition (spec 2026-12-24-go-to-definition)

RANGE = {"start": {"line": 3, "character": 6}, "end": {"line": 3, "character": 9}}


def _located(path) -> list[dict]:
    """What pylsp answers: on Windows its uris have a lower-case drive letter."""
    uri = path.as_uri()
    return [{"uri": uri[:8] + uri[8].lower() + uri[9:], "range": RANGE}]


def _jump(origin, target) -> SimpleNamespace:
    to = {"uri": target.as_uri(), "line": 4, "column": 7, "length": 3}
    return _event(**{"from": {"uri": origin.as_uri(), "line": 2, "column": 5}, "to": to})


def test_definition_answers_location_and_text(tmp_path):
    target = _write(tmp_path / "b.py", "y = 2\n")

    async def flow():
        area, uri = await _completing(tmp_path, result=_located(target))
        await area._on_definition(_event(id=1, uri=uri, line=2, character=5))
        return area, uri

    area, uri = asyncio.run(flow())
    found = {"uri": target.resolve().as_uri(), "range": RANGE, "text": "y = 2\n"}
    assert area.editor.answers == [(1, [found])]
    params = {"textDocument": {"uri": uri}, "position": {"line": 2, "character": 5}}
    assert area.lsp.requests == [("textDocument/definition", params)]


def test_definition_in_open_tab_has_no_text(tmp_path):
    async def flow():
        area, uri = await _completing(tmp_path, result=_located(tmp_path / "a.py"))
        await area._on_definition(_event(id=1, uri=uri, line=0, character=0))
        return area, uri

    area, uri = asyncio.run(flow())
    assert area.editor.answers == [(1, [{"uri": uri, "range": RANGE, "text": None}])]


def test_definition_unreadable_target_has_no_text(tmp_path):
    target = tmp_path / "b.py"
    target.write_bytes(b"caf\xe9 = 1\n")

    async def flow():
        area, uri = await _completing(tmp_path, result=_located(target))
        await area._on_definition(_event(id=1, uri=uri, line=0, character=0))
        return area

    [(_, [found])] = asyncio.run(flow()).editor.answers
    assert found == {"uri": target.resolve().as_uri(), "range": RANGE, "text": None}


def test_definition_failures_answer_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(editor_area, "COMPLETION_TIMEOUT", 0.05)

    async def flow():
        area, uri = await _completing(tmp_path, error=ServerStopped())
        await area._on_definition(_event(id=1, uri=uri, line=0, character=0))
        area.lsp = CompletingLsp()  # never answers
        await area._on_definition(_event(id=2, uri=uri, line=0, character=0))
        md = (tmp_path / "notes.md").as_uri()
        await area._on_definition(_event(id=3, uri=md, line=0, character=0))
        area.lsp = None
        await area._on_definition(_event(id=4, uri=uri, line=0, character=0))
        return area

    assert asyncio.run(flow()).editor.answers == [(1, []), (2, []), (3, []), (4, [])]


def test_goto_and_back(tmp_path):
    a, b = _write(tmp_path / "a.py"), _write(tmp_path / "b.py")

    async def flow():
        area, _ = _area()
        await area.open(a)  # a preview tab: the jump replaces it
        await area._on_goto(_jump(a, b))
        there = area.tabs.active.path
        await area.go_back()
        return area, there

    area, there = asyncio.run(flow())
    assert there == b and area.tabs.active.path == a
    assert area.editor.revealed == [(b.as_uri(), 4, 7, 3), (a.as_uri(), 2, 5, 0)]


def test_goto_that_fails_keeps_no_history(tmp_path):
    a = _write(tmp_path / "a.py")

    async def flow():
        area, shown = _area()
        await area.open(a)
        await area._on_goto(_jump(a, tmp_path / "gone.py"))
        await area.go_back()
        return area, shown

    area, shown = asyncio.run(flow())
    assert shown and area.editor.revealed == []
    assert area.tabs.active.path == a


def test_back_without_history_does_nothing(tmp_path):
    async def flow():
        area, _ = _area()
        await area.go_back()
        return area

    assert asyncio.run(flow()).editor.revealed == []


def test_library_file_is_read_only_and_not_sent_to_the_server(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    library = _write(tmp_path / "lib.py")

    async def flow():
        area, _ = _area()
        area.root = project
        area.lsp = CompletingLsp(result=[])
        await area.open(library)
        event = _event(id=1, uri=library.as_uri(), line=0, character=0)
        await area._on_definition(event)
        read_only = area.tabs.active.read_only
        await area.close(area.tabs.active)
        return area, read_only

    area, read_only = asyncio.run(flow())
    assert read_only and area.lsp.calls == []
    assert [method for method, _ in area.lsp.requests] == ["textDocument/definition"]


def test_venv_file_is_read_only(tmp_path):
    (tmp_path / ".venv").mkdir()
    inside, own = _write(tmp_path / ".venv" / "m.py"), _write(tmp_path / "a.py")

    async def flow():
        area, _ = _area()
        area.root = tmp_path
        await area.open(inside, preview=False)
        await area.open(own, preview=False)
        return [t.read_only for t in area.tabs.tabs]

    assert asyncio.run(flow()) == [True, False]


@pytest.mark.parametrize("answer", [None, TimeoutError(), RuntimeError("client gone")])
def test_save_without_an_answer_keeps_the_tab_dirty(tmp_path, answer):
    path = _write(tmp_path / "a.py")

    async def get_text(uri):
        if answer is not None:
            raise answer

    async def flow():
        area, shown = _area()
        await area.open(path, preview=False)
        area.tabs.set_dirty(path, True)
        area.editor.get_text = get_text
        return await area.save(), area.tabs.active.dirty, shown

    saved, dirty, shown = asyncio.run(flow())
    assert saved is False and dirty and len(shown) == 1
    assert path.read_text(encoding="utf-8") == "x = 1\n"


def test_shortcut_runs_a_command(tmp_path):
    ran: list = []

    async def run():
        ran.append("run")

    area, _ = _area()
    area.commands["f5"] = run
    asyncio.run(area._on_shortcut(_event(key="f5")))
    asyncio.run(area._on_shortcut(_event(key="shift+f5")))  # nothing assigned: ignored
    assert ran == ["run"]
    shortcuts = EditorArea(area.page).editor.shortcuts
    assert {"f5", "shift+f5", "ctrl+shift+f5"} <= set(shortcuts)


# Breakpoints (spec 2026-12-25-breakpoints)

HANDLER = "def f():\n    a = 1\n    b = 2\n    c = 3\n"


def _break_area(root):
    area, _ = _area()
    area.root = root
    area.breakpoints = Breakpoints(root)
    saved: list[str] = []
    area.on_breakpoints = lambda: saved.append(area.breakpoints.dump())
    return area, saved


async def _click(area, path, line):
    await area._on_breakpoint_click(_event(uri=path.as_uri(), line=line))


def test_breakpoint_click_toggles(tmp_path):
    path = _write(tmp_path / "a.py", HANDLER)

    async def flow():
        area, saved = _break_area(tmp_path)
        await area.open(path)
        assert area.editor.breaks[path.as_uri()] == []  # the margin shows, with no marks
        await _click(area, path, 3)
        await _click(area, path, 1)  # the def: first line of the body
        assert area.editor.breaks[path.as_uri()] == [2, 3]
        assert saved[-1] == '{"a.py": [2, 3]}'
        await _click(area, path, 1)
        await _click(area, path, 3)
        assert area.editor.breaks[path.as_uri()] == []
        assert saved[-1] == "{}"
        assert area.editor.announced == [  # for screen readers: the dot is only a drawing
            "Breakpoint added on line 3",
            "Breakpoint added on line 2",
            "Breakpoint removed from line 2",
            "Breakpoint removed from line 3",
        ]

    asyncio.run(flow())


def test_breakpoints_only_in_the_projects_python_files(tmp_path):
    root = tmp_path / "app"
    (root / ".venv").mkdir(parents=True)
    paths = [
        _write(root / "notes.md"),
        _write(root / ".venv" / "lib.py"),
        _write(tmp_path / "x.py"),
    ]

    async def flow():
        area, _ = _break_area(root)
        for path in paths:
            await area.open(path, preview=False)
            await _click(area, path, 1)
        assert area.editor.breaks == {}
        assert area.breakpoints.files == {}

    asyncio.run(flow())


def test_edits_to_the_projects_python_are_told(tmp_path):
    code, notes = _write(tmp_path / "a.py", "x\n"), _write(tmp_path / "a.md", "x\n")

    async def flow():
        area, _ = _break_area(tmp_path)
        edited = []
        area.on_edited = edited.append
        for path in (code, notes):
            await area.open(path)
            area._on_edit(_event(uri=path.as_uri(), changes=[]))
        area._on_edit(_event(uri="file:///gone.py", changes=[]))
        assert edited == [code]

    asyncio.run(flow())


def test_go_to_and_back(tmp_path):
    a, b = _write(tmp_path / "a.py", "x\n"), _write(tmp_path / "b.py", "y\n")

    async def flow():
        area, _ = _area()
        await area.go_to(a, 1)  # nothing open to come back to
        assert not area._back
        area.editor.position = {"uri": a.as_uri(), "line": 7, "column": 2}
        await area.go_to(b, 4)
        assert area.editor.revealed[-1] == (b.as_uri(), 4, 1, 0)
        await area.go_to(tmp_path / "gone.py", 4)
        assert len(area._back) == 1
        await area.go_back()
        assert area.editor.revealed[-1] == (a.as_uri(), 7, 2, 0)

    asyncio.run(flow())


def test_users_code(tmp_path):
    area, _ = _area()
    area.root = tmp_path
    form = [_write(tmp_path / f"f{end}", "") for end in (".pydeiform", "_ui.py", ".py")]
    assert area.users_code(form[2])
    assert not area.users_code(form[1])  # generated
    assert not area.users_code(tmp_path / ".venv" / "lib.py")
    assert not area.users_code(tmp_path.parent / "other.py")


def test_hover_always_answers(tmp_path):
    async def flow():
        area, _ = _area()
        await area._on_hover(_event(id=1, expression="note"))  # nobody to ask

        async def evaluate(expression):
            return f"{expression}: int = 1"

        area.on_evaluate = evaluate
        await area._on_hover(_event(id=2, expression="note"))
        assert area.editor.answers == [(1, None), (2, "note: int = 1")]

    asyncio.run(flow())


def test_breakpoints_return_when_the_file_is_reopened(tmp_path):
    path = _write(tmp_path / "a.py", HANDLER)

    async def flow():
        area, saved = _break_area(tmp_path)
        area.breakpoints.set(path, [3])
        await area.open(path)
        assert area.editor.breaks[path.as_uri()] == [3]
        area._on_breakpoints_moved(_event(uri=path.as_uri(), lines=[4]))
        assert saved == ['{"a.py": [4]}']
        await area.close(area.tabs.active)
        assert area.breakpoints.get(path) == [4]

    asyncio.run(flow())


def test_closing_without_saving_restores_the_saved_lines(tmp_path, monkeypatch):
    path = _write(tmp_path / "a.py", HANDLER)

    async def dont_save(*args):
        return 1

    monkeypatch.setattr(editor_area, "choose", dont_save)

    async def flow():
        area, saved = _break_area(tmp_path)
        await area.open(path)
        await _click(area, path, 2)
        area.tabs.set_dirty(path, True)
        area._on_breakpoints_moved(_event(uri=path.as_uri(), lines=[7]))
        assert await area.save()
        area.tabs.set_dirty(path, True)
        area._on_breakpoints_moved(_event(uri=path.as_uri(), lines=[9]))
        await area.close(area.tabs.active)
        assert saved[-1] == '{"a.py": [7]}'

    asyncio.run(flow())


def test_closing_the_studio_without_saving_restores_them_too(tmp_path):
    path = _write(tmp_path / "a.py", HANDLER)

    async def flow():
        area, saved = _break_area(tmp_path)
        await area.open(path)
        await _click(area, path, 2)
        area.tabs.set_dirty(path, True)
        area._on_breakpoints_moved(_event(uri=path.as_uri(), lines=[9]))
        area.discard_changes()
        assert saved[-1] == '{"a.py": [2]}'

    asyncio.run(flow())


def test_breakpoints_follow_the_explorer(tmp_path):
    path, other = _write(tmp_path / "a.py", HANDLER), tmp_path / "b.py"

    async def flow():
        area, saved = _break_area(tmp_path)
        area.breakpoints.set(path, [2])
        await area.open(path)
        await area.renamed(path, other)
        assert saved[-1] == '{"b.py": [2]}'
        await area.renamed(other, tmp_path / "b.txt")  # no longer Python
        assert saved[-1] == "{}"
        assert area.editor.breaks[(tmp_path / "b.txt").as_uri()] is None
        await area.renamed(tmp_path / "b.txt", path)
        assert area.editor.breaks[path.as_uri()] == []
        await _click(area, path, 2)
        await area.deleted([path])
        assert saved[-1] == "{}"

    asyncio.run(flow())


def test_clear_and_landed_breakpoints(tmp_path):
    path, closed = _write(tmp_path / "a.py", HANDLER), tmp_path / "b.py"

    async def flow():
        area, saved = _break_area(tmp_path)
        area.breakpoints.set(closed, [1])
        await area.open(path)
        await _click(area, path, 3)
        await area.breakpoints_landed(path, [2, 2])  # as the debugger moved them
        await area.breakpoints_landed(closed, [5])
        assert area.editor.breaks == {path.as_uri(): [2]}
        assert saved[-1] == '{"a.py": [2], "b.py": [5]}'
        await area.clear_breakpoints()
        assert area.editor.breaks == {path.as_uri(): []}
        assert saved[-1] == "{}"

    asyncio.run(flow())


def test_f9_asks_the_editor_for_its_line(tmp_path):
    path = _write(tmp_path / "a.py", HANDLER)

    async def flow():
        area, _ = _break_area(tmp_path)
        await area.toggle_breakpoint()  # no file open
        await area.open(path)
        await area._on_shortcut(_event(key="f9"))
        assert area.editor.toggles == 1

    asyncio.run(flow())


def test_double_click_pins_a_preview_tab(tmp_path):
    path = tmp_path / "a.py"
    path.write_text("x = 1\n", encoding="utf-8")

    async def flow():
        area, _ = _area()
        await area.open(path)
        assert area.tabs.active.preview
        for expected in (True, False):
            chip = area._bar.controls[0]
            assert chip.on_double_tap is None  # it would delay on_tap
            await chip.on_tap(None)
            assert area.tabs.active.preview is expected

    asyncio.run(flow())


# Replace in files (spec 2026-12-26-find-replace)


def _found(root, query, texts=None):
    pattern = compile_query(query, True, False, False)
    return search_project(root, pattern, texts=texts)[0]


def test_replace_in_an_open_tab_does_not_write_the_file(tmp_path):
    area, _ = _area()
    path = tmp_path / "a.py"
    path.write_bytes(b"foo\r\n\xf0\x9f\x98\x80foo\r\n")
    edits = []

    async def edit_text(uri, changes):
        edits.extend(changes)

    area.editor.edit_text = edit_text

    async def flow():
        await area.open(path)
        assert await area.replace(path, _found(tmp_path, "foo"), "x", False)

    asyncio.run(flow())
    assert edits == [
        {"line": 1, "column": 1, "length": 3, "text": "x"},
        {"line": 2, "column": 3, "length": 3, "text": "x"},
    ]
    assert area.tabs.find(path).dirty and path.read_bytes().startswith(b"foo")


def test_replace_in_a_closed_file_keeps_bom_and_line_ends(tmp_path):
    area, _ = _area()
    path = tmp_path / "a.py"
    path.write_bytes(b"\xef\xbb\xbffoo\r\nfoo\r\n")
    asyncio.run(area.replace(path, _found(tmp_path, "foo"), "x", False))
    assert path.read_bytes() == b"\xef\xbb\xbfx\r\nx\r\n"


def test_replace_leaves_a_changed_file_alone(tmp_path):
    area, _ = _area()
    path = tmp_path / "a.py"
    path.write_text("foo\n", "utf-8")
    matches = _found(tmp_path, "foo")
    path.write_text("foo2\n", "utf-8")

    async def flow():
        assert not await area.replace(path, matches, "x", False)
        await area.open(path)
        assert not await area.replace(path, matches, "x", False)

    asyncio.run(flow())
    assert path.read_text("utf-8") == "foo2\n" and not area.tabs.find(path).dirty


def test_unsaved_texts_are_the_ones_of_the_changed_tabs(tmp_path):
    area, _ = _area()
    for name in ("a.py", "b.py"):
        (tmp_path / name).write_text("disk", "utf-8")
    changed = []
    area.on_text = lambda: changed.append(1)

    async def flow():
        await area.open(tmp_path / "a.py", preview=False)
        await area.open(tmp_path / "b.py", preview=False)
        uri = (tmp_path / "b.py").as_uri()
        area.editor.docs[uri] = "typed"
        area._on_change(SimpleNamespace(data=json.dumps({"uri": uri, "dirty": True})))
        area._on_edit(SimpleNamespace(data=json.dumps({"uri": uri, "changes": []})))
        return await area.unsaved_texts()

    assert asyncio.run(flow()) == {tmp_path / "b.py": "typed"}
    assert changed == [1]


# Session and tabs (spec 2026-12-26-session-explorer)


def test_tabs_come_back(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    for path in (root / "a.py", root / "b.py", root / "gone.py", tmp_path / "library.py"):
        path.write_text("x", "utf-8")
    area, shown = _area()
    area.root = root

    async def leave():
        await area.open(root / "a.py", preview=False)
        await area.open(root / "gone.py", preview=False)
        await area.open(tmp_path / "library.py", preview=False)
        await area.open(root / "b.py")
        await area.activate(area.tabs.find(root / "a.py"))

    asyncio.run(leave())
    text = area.session()
    (root / "gone.py").unlink()
    again, shown = _area()
    again.root = root
    asyncio.run(again.restore_session(text))
    assert [(t.path.name, t.preview) for t in again.tabs.tabs] == [("a.py", False), ("b.py", True)]
    assert again.tabs.active.path == root / "a.py" and shown == []


@pytest.mark.parametrize("text", [None, "", "{", "[]", "3", '{"tabs": 3}', '{"tabs": [[1, 2]]}'])
def test_damaged_session(tmp_path, text):
    area, _ = _area()
    area.root = tmp_path
    asyncio.run(area.restore_session(text))
    assert area.tabs.tabs == []


def test_session_without_the_active_tab(tmp_path):
    (tmp_path / "a.py").write_text("", "utf-8")
    area, _ = _area()
    area.root = tmp_path
    text = json.dumps({"tabs": [["a.py", False]], "active": "gone.py"})
    asyncio.run(area.restore_session(text))
    assert area.tabs.active.path == tmp_path / "a.py"


def test_deleted_mark_leaves_when_the_same_file_comes_back(tmp_path):
    path = tmp_path / "a.py"
    path.write_text("x", "utf-8")
    area, _ = _area()

    async def flow():
        await area.open(path)
        path.rename(tmp_path / "bin")
        await area.check_disk()
        assert area.tabs.active.deleted
        (tmp_path / "bin").rename(path)  # the same time and size
        await area.check_disk()
        assert not area.tabs.active.deleted

    asyncio.run(flow())


def test_typed_preview_is_not_replaced(tmp_path):
    for name in ("a.py", "b.py", "c.py"):
        (tmp_path / name).write_text("x\r\n", "utf-8", newline="")
    area, _ = _area()

    async def flow():
        await area.open(tmp_path / "a.py")
        await area.open(tmp_path / "b.py")  # nothing typed: it takes the place of a.py
        area.editor.docs[(tmp_path / "b.py").as_uri()] = "typed"  # the change event is late
        await area.open(tmp_path / "c.py")

    asyncio.run(flow())
    assert [(t.path.name, t.preview) for t in area.tabs.tabs] == [("b.py", False), ("c.py", True)]


def test_tabs_with_the_same_name_show_their_folder(tmp_path):
    area, _ = _area()
    area.root = tmp_path
    for name in ("services/users.py", "forms/users.py", "main.py"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        asyncio.run(area.open(_write(path), preview=False))
    chips = [{t.value for t in _texts(area._chip(tab))} for tab in area.tabs.tabs]
    assert chips == [{"users.py", "services"}, {"users.py", "forms"}, {"main.py"}]
    assert area._chip(area.tabs.tabs[0]).content.tooltip == "services/users.py"
