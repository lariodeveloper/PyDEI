"""Designer → editor event flow (spec 2026-12-13-designer-editor): no edit loses code."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest
from parso.utils import split_lines

from pydei.designer import CodeEditError, create_project, ops
from pydei.studio.editor_area import EditorArea
from pydei.studio.environment import find_runtime_dir
from pydei.studio.event_flow import default_event, open_event_method
from pydei.studio.state import StudioState


class FakeEditor:
    def __init__(self) -> None:
        self.docs: dict[str, str] = {}
        self.revealed: list[tuple] = []

    async def open_document(self, uri, text, language, read_only=False):
        self.docs[uri] = text

    async def get_text(self, uri):
        text = self.docs.get(uri)
        await asyncio.sleep(0)  # a real round trip to the client lets other tasks run
        return text

    async def insert_text(self, uri, line, text):
        lines = split_lines(self.docs[uri], keepends=True)
        if line > len(lines):
            self.docs[uri] += text
        else:
            self.docs[uri] = "".join(lines[: line - 1]) + text + "".join(lines[line - 1 :])

    async def reveal(self, uri, line, column, length):
        self.revealed.append((uri, line, column, length))

    async def replace_text(self, uri, text):
        self.docs[uri] = text

    async def mark_saved(self, uri): ...
    async def show_document(self, uri): ...
    async def close_document(self, uri):
        self.docs.pop(uri, None)


@pytest.fixture
def setup(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    state = StudioState(project)
    state.open_form(project.main_form)
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.save()
    page = SimpleNamespace(
        theme_mode=ft.ThemeMode.LIGHT, platform_brightness=None, show_dialog=lambda d: None
    )
    area = EditorArea(page)
    area.editor = FakeEditor()
    py = state.form_path.with_name("main_window.py")
    return state, area, btn, py


def _run(state, area, btn, name="on_button1_click"):
    return asyncio.run(open_event_method(state, area, btn.id, "on_click", name, False))


def _doc(area, py) -> str:
    return area.editor.docs[py.as_uri()]


def test_open_dirty_tab_gets_method_disk_untouched(setup):
    state, area, btn, py = setup
    disk = py.read_bytes()
    asyncio.run(area.open(py))
    area.editor.docs[py.as_uri()] += "# mine\n"
    area.tabs.set_dirty(py, True)
    _run(state, area, btn)
    assert "# mine" in _doc(area, py)
    assert "def on_button1_click(self, event):" in _doc(area, py)
    assert py.read_bytes() == disk
    assert area.tabs.find(py).dirty
    assert btn.events == {"on_click": "on_button1_click"}


def test_open_clean_tab_becomes_dirty(setup):
    state, area, btn, py = setup
    disk = py.read_bytes()
    asyncio.run(area.open(py))
    _run(state, area, btn)
    assert py.read_bytes() == disk
    assert area.tabs.find(py).dirty
    assert "def on_button1_click(self, event):" in _doc(area, py)


def test_closed_file_written_and_opened(setup):
    state, area, btn, py = setup
    _run(state, area, btn)
    assert "def on_button1_click(self, event):" in py.read_text(encoding="utf-8")
    tab = area.tabs.find(py)
    assert tab is not None and not tab.preview and not tab.dirty
    uri, line, column, length = area.editor.revealed[-1]
    pass_line = _doc(area, py).splitlines()[line - 1]
    assert uri == py.as_uri() and length == 4
    assert pass_line[column - 1 : column + 3] == "pass"


def test_method_only_in_buffer_just_navigates(setup):
    state, area, btn, py = setup
    disk = py.read_bytes()
    asyncio.run(area.open(py))
    text = _doc(area, py) + "\n    def on_button1_click(self, event):\n        print(1)\n"
    area.editor.docs[py.as_uri()] = text
    _run(state, area, btn)
    assert _doc(area, py) == text
    assert py.read_bytes() == disk
    uri, line, column, length = area.editor.revealed[-1]
    assert text.splitlines()[line - 1][column - 1 :].startswith("on_button1_click")
    assert length == len("on_button1_click")


def test_method_deleted_in_buffer_is_reinserted(setup):
    state, area, btn, py = setup
    original = py.read_text(encoding="utf-8")
    py.write_text(original + "\n    def on_button1_click(self, event):\n        pass\n")
    disk = py.read_bytes()
    asyncio.run(area.open(py))
    area.editor.docs[py.as_uri()] = original  # deleted in the editor, not saved
    _run(state, area, btn)
    assert _doc(area, py).count("def on_button1_click") == 1
    assert py.read_bytes() == disk


def test_missing_class_binds_nothing(setup):
    state, area, btn, py = setup
    form_bytes = state.form_path.read_bytes()
    asyncio.run(area.open(py))
    area.editor.docs[py.as_uri()] = "x = 1\n"
    with pytest.raises(CodeEditError):
        _run(state, area, btn)
    assert btn.events == {}
    assert state.form_path.read_bytes() == form_bytes


def test_insert_then_save_keeps_both(setup):
    state, area, btn, py = setup
    asyncio.run(area.open(py))
    area.editor.docs[py.as_uri()] += "# mine\n"
    area.tabs.set_dirty(py, True)
    _run(state, area, btn)
    assert asyncio.run(area.save(area.tabs.find(py)))
    saved = py.read_text(encoding="utf-8")
    assert "# mine" in saved and "def on_button1_click(self, event):" in saved


def test_insert_into_broken_buffer_keeps_every_line(setup):
    state, area, btn, py = setup
    asyncio.run(area.open(py))
    text = _doc(area, py) + "\n    def other(self):\n        foo(\n"
    area.editor.docs[py.as_uri()] = text
    _run(state, area, btn)
    lines = iter(_doc(area, py).splitlines())
    assert all(any(old == new for new in lines) for old in text.splitlines())


def test_insert_at_end_of_buffer(setup):
    state, area, btn, py = setup
    asyncio.run(area.open(py))
    area.editor.docs[py.as_uri()] = _doc(area, py).rstrip("\n")
    _run(state, area, btn)
    assert _doc(area, py).endswith("def on_button1_click(self, event):\n        pass\n")


def test_preview_tab_gets_pinned(setup):
    state, area, btn, py = setup
    asyncio.run(area.open(py, preview=True))
    assert area.tabs.find(py).preview
    _run(state, area, btn)
    assert area.tabs.find(py).preview is False


def test_default_event():
    assert default_event("Button") == "on_click"
    assert default_event("Form") == "on_load"
    assert default_event("TextField") == "on_change"
    assert default_event("Column") is None


@pytest.mark.parametrize("name", ["my method", "class", "1x"])
def test_invalid_name_writes_nothing(setup, name):  # final review Critical 1
    state, area, btn, py = setup
    disk = py.read_bytes()
    with pytest.raises(CodeEditError):
        _run(state, area, btn, name)
    assert py.read_bytes() == disk and btn.events == {}


def test_reload_prompt_comes_before_the_insert(setup, monkeypatch):  # final review Minor 3
    """Clean tab, file changed outside: the user is asked before the method is inserted, so
    reloading cannot drop it after the form was bound."""
    from pydei.studio import editor_area

    async def choose(page, title, message, options):
        return 0  # Reload

    monkeypatch.setattr(editor_area, "choose", choose)
    state, area, btn, py = setup
    asyncio.run(area.open(py))
    py.write_text(py.read_text(encoding="utf-8") + "# outside\n", encoding="utf-8")
    _run(state, area, btn)
    assert "# outside" in _doc(area, py)
    assert "def on_button1_click(self, event):" in _doc(area, py)


def test_two_quick_requests_insert_once(setup):  # final review Minor 2
    from pydei.studio.window import Studio

    state, area, btn, py = setup
    asyncio.run(area.open(py))

    async def both():
        studio = Studio(state.project.root)
        studio.state, studio.editor = state, area

        async def to_front(): ...

        studio.main_page = SimpleNamespace(window=SimpleNamespace(to_front=to_front))
        args = (btn.id, "on_click", "on_button1_click", False)
        await asyncio.gather(studio.open_event_method(*args), studio.open_event_method(*args))

    asyncio.run(both())
    assert _doc(area, py).count("def on_button1_click") == 1


def test_selects_the_body_after_a_form_feed(setup):
    """Monaco breaks lines only at "\\n"; str.splitlines() also does at a form feed."""
    state, area, btn, py = setup
    py.write_bytes(b"# a\x0cb\n" + py.read_bytes())
    _run(state, area, btn)
    [(_, line, column, length)] = area.editor.revealed
    assert _doc(area, py).split("\n")[line - 1][column - 1 :][:length] == "pass"
