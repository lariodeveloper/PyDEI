"""Designer → editor event flow (spec 2026-12-13-designer-editor): no edit loses code."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest
from parso.utils import split_lines

from pydei.designer import CodeEditError, create_form, create_project, ops
from pydei.designer.code import NameEdit, apply_edits
from pydei.studio import code_sync
from pydei.studio.code_sync import CodeSync
from pydei.studio.editor_area import EditorArea
from pydei.studio.environment import find_runtime_dir
from pydei.studio.event_flow import default_event, open_event_method
from pydei.studio.state import StudioState
from pydei.studio.strings import TEXT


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


def test_tells_if_the_method_is_new_and_when_it_is_written(setup):
    state, area, btn, py = setup
    seen = []

    async def written():
        seen.append(("on_button1_click" in py.read_text("utf-8"), dict(btn.events)))

    args = (state, area, btn.id, "on_click", "on_button1_click", False, written)
    assert asyncio.run(open_event_method(*args)) is True
    assert seen == [(True, {})]  # before the event has it: else it would seem to be missing
    assert asyncio.run(open_event_method(*args)) is False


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
        studio.designer_page = SimpleNamespace(show_dialog=lambda message: None)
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


# Names renamed in the form and in its code together (spec 2026-12-26-events-sync)

CODE = """class MainWindow(MainWindowUI):
    def on_button1_click(self, event):
        print("😀"); self.button1.text = "x"  # button1

    def other(self, event): ...
"""
RENAMED = CODE.replace("on_button1_click", "on_save_click").replace("self.button1", "self.save")


class Editor(FakeEditor):
    async def rename_document(self, old_uri, new_uri, language):
        self.docs[new_uri] = self.docs.pop(old_uri)

    async def edit_text(self, uri, edits):
        text = self.docs[uri]
        lines = text.split("\n")
        changes = []
        for e in edits:
            units = lines[e["line"] - 1].encode("utf-16-le")
            at, end = (e["column"] - 1) * 2, (e["column"] - 1 + e["length"]) * 2
            column = len(units[:at].decode("utf-16-le")) + 1
            old = units[at:end].decode("utf-16-le")
            changes.append(NameEdit(e["line"], column, old, e["text"]))
        self.docs[uri] = apply_edits(text, changes)


class Studio(SimpleNamespace):
    def save(self):
        self.state.save()


@pytest.fixture
def studio(setup, monkeypatch):
    state, area, btn, py = setup
    area.editor = Editor()
    py.write_bytes(CODE.replace("\n", "\r\n").encode())
    state.apply(ops.set_event, btn.id, "on_click", "on_button1_click")
    state.save()
    studio = Studio(state=state, editor=area, designer_page=None, event_lock=asyncio.Lock())
    studio.sync, studio.btn, studio.py = CodeSync(studio), btn, py
    studio.asked, studio.answers, studio.errors, studio.messages = [], [], [], []

    async def choose(page, title, message, options):
        assert state.typing  # Ctrl+Z and Delete are not for the form behind the question
        studio.asked.append((message, options))
        answer = studio.answers.pop(0)
        if callable(answer):
            answer()
            answer = TEXT["rename"]
        return options.index(answer)

    async def show_error(page, title, text):
        studio.errors.append(text)

    monkeypatch.setattr(code_sync, "choose", choose)
    monkeypatch.setattr(code_sync, "show_error", show_error)
    monkeypatch.setattr(code_sync, "show_message", lambda page, text: studio.messages.append(text))
    return studio


def node(studio):
    return ops.find_node(studio.state.doc, studio.btn.id)


def disk(studio):
    return studio.py.read_bytes().decode().replace("\r\n", "\n")


def rename(studio, *answers, name="save"):
    studio.answers += answers
    asyncio.run(studio.sync.rename_component(studio.btn.id, name))


def test_rename_a_component_in_a_closed_file(studio):
    rename(studio, TEXT["rename"])
    assert disk(studio) == RENAMED and b"\r\n" in studio.py.read_bytes()
    assert (node(studio).name, node(studio).events) == ("save", {"on_click": "on_save_click"})
    assert not studio.state.dirty and not studio.state.typing
    assert len(studio.asked[0][0].content.controls) == 4  # two lines, before and after


def test_rename_in_an_open_tab_leaves_the_disk(studio):
    asyncio.run(studio.editor.open(studio.py))
    rename(studio, TEXT["rename"])
    assert studio.editor.editor.docs[studio.py.as_uri()] == RENAMED
    assert studio.editor.tabs.find(studio.py).dirty and disk(studio) == CODE


def test_rename_only_in_the_form_keeps_the_event(studio):
    rename(studio, TEXT["only_form"])
    assert disk(studio) == CODE
    assert (node(studio).name, node(studio).events) == ("save", {"on_click": "on_button1_click"})


def test_cancel_changes_nothing(studio):
    rename(studio, TEXT["cancel"])
    assert disk(studio) == CODE and node(studio).name == "button1"


def test_no_question_when_the_code_does_not_use_the_name(studio):
    studio.py.write_text("class MainWindow(MainWindowUI): ...\n")
    rename(studio)
    assert studio.asked == [] and node(studio).name == "save"
    studio.py.unlink()
    rename(studio, name="again")
    assert studio.errors == [] and node(studio).name == "again"


def test_rename_binds_the_method_that_is_already_in_the_code(studio):
    text = CODE.replace("on_button1_click", "on_save_click").replace("self.button1", "self")
    studio.py.write_text(text, encoding="utf-8")
    rename(studio)
    assert studio.asked == [] and disk(studio) == text
    assert (node(studio).name, node(studio).events) == ("save", {"on_click": "on_save_click"})


def test_rename_keeps_a_method_that_another_base_class_can_have(studio):
    text = CODE.replace("on_button1_click", "on_save_click").replace("self.button1", "self")
    text = text.replace("(MainWindowUI)", "(Base, MainWindowUI)")
    studio.py.write_text(text, encoding="utf-8")
    rename(studio)
    assert node(studio).events == {"on_click": "on_button1_click"}


def test_a_name_the_code_uses_for_something_else(studio):
    rename(studio, TEXT["only_form"], name="other")
    assert TEXT["rename"] not in studio.asked[0][1]
    assert disk(studio) == CODE and node(studio).name == "other"


def test_code_changed_during_the_question(studio):
    changed = CODE + "# more\n"
    rename(studio, lambda: studio.py.write_text(changed, encoding="utf-8"))
    assert disk(studio) == changed and node(studio).name == "button1"
    assert studio.errors == [TEXT["changed_meanwhile"]]


def test_another_form_opened_during_the_question(studio):
    rename(studio, lambda: studio.state.open_form(studio.state.form_path))
    assert disk(studio) == CODE and node(studio).name == "button1"
    assert studio.errors == [TEXT["changed_meanwhile"]]


def test_undo_and_redo_take_the_code_along(studio):
    rename(studio, *[TEXT["rename"]] * 3)
    asyncio.run(studio.sync.undo())
    assert disk(studio) == CODE and node(studio).name == "button1"
    assert node(studio).events == {"on_click": "on_button1_click"} and studio.messages == []
    asyncio.run(studio.sync.redo())
    assert disk(studio) == RENAMED and node(studio).name == "save"
    studio.answers.append(TEXT["cancel"])
    asyncio.run(studio.sync.undo())
    assert disk(studio) == RENAMED and node(studio).name == "save"


def test_undo_of_a_choice_of_method_is_not_a_rename(studio):
    studio.state.bind_event(studio.btn.id, "on_click", "other")
    asyncio.run(studio.sync.undo())
    assert node(studio).events == {"on_click": "on_button1_click"}
    assert studio.asked == [] and disk(studio) == CODE


def rename_method(studio, monkeypatch, new, *answers):
    async def ask_text(*args):
        return new

    monkeypatch.setattr(code_sync, "ask_text", ask_text)
    studio.answers += answers
    asyncio.run(studio.sync.rename_method("on_button1_click"))


def test_rename_a_method(studio, monkeypatch):
    rename_method(studio, monkeypatch, "go", TEXT["rename"])
    assert disk(studio) == CODE.replace("on_button1_click", "go")
    assert node(studio).events == {"on_click": "go"}
    assert studio.asked[0][1] == [TEXT["rename"], TEXT["cancel"]]


@pytest.mark.parametrize(("new", "errors"), [(None, 0), ("not valid", 1), ("other", 1)])
def test_a_method_that_cannot_be_renamed(studio, monkeypatch, new, errors):
    rename_method(studio, monkeypatch, new)
    assert disk(studio) == CODE and len(studio.errors) == errors
    assert node(studio).events == {"on_click": "on_button1_click"}


def test_unbind_says_the_method_stays(studio):
    asyncio.run(studio.sync.refresh())
    assert studio.sync.methods.handlers == ["on_button1_click", "other"]
    studio.sync.unbind(studio.btn.id, "on_click")
    assert node(studio).events == {} and not studio.state.dirty
    assert "on_button1_click" in studio.messages[0]


def test_methods_are_unknown_when_the_code_cannot_be_read(studio):
    studio.py.write_bytes(b"\xff")
    asyncio.run(studio.sync.refresh())
    assert studio.sync.methods is None


# Rename a form (spec 2026-12-26-rename-forms)


@pytest.fixture
def forms(studio):
    studio.moved = []
    studio.form_renamed = lambda old, new: studio.moved.append((old.name, new.name))
    return studio


def rename_form(studio, *answers, name="home"):
    studio.answers += answers
    asyncio.run(studio.sync.rename_form(None, studio.state.form_path, name))


def test_rename_the_open_form_with_unsaved_changes(forms):
    state, editor, py = forms.state, forms.editor, forms.py
    main = state.project.root / "src" / "main.py"
    asyncio.run(editor.open(py, preview=False))
    asyncio.run(editor.open(main, preview=False))
    editor.editor.docs[main.as_uri()] += "# mine\n"
    editor.tabs.set_dirty(main, True)
    state.apply(ops.set_prop, forms.btn.id, "text", "Go")
    rename_form(forms, TEXT["rename"])

    assert forms.errors == [] and forms.moved == [("main_window.pydeiform", "home.pydeiform")]
    assert state.form_path.name == "home.pydeiform" and state.project.main_form == state.form_path
    assert not state.dirty and not state.can_undo and state.selected == [state.doc.form.id]
    assert node(forms).props["text"] == "Go"
    text = main.read_text(encoding="utf-8")
    assert "from forms.home import Home" in text and text.endswith("# mine\n")
    assert [t.path.name for t in editor.tabs.tabs] == ["home.py", "main.py"]
    assert editor.tabs.dirty_tabs() == [] and not py.exists()
    assert editor.editor.docs[main.as_uri()] == text
    assert "class Home(" in editor.editor.docs[py.with_name("home.py").as_uri()]
    note = forms.asked[0][0].content.controls[-1].value
    assert note == TEXT["saved_first"].format(names="main.py, main_window.pydeiform")


def test_cancel_the_rename_of_a_form(forms):
    asyncio.run(forms.editor.open(forms.py))
    forms.editor.tabs.set_dirty(forms.py, True)
    rename_form(forms, TEXT["cancel"])
    assert forms.py.exists() and forms.editor.tabs.find(forms.py).dirty and forms.moved == []


def test_a_form_that_cannot_be_renamed(forms):
    rename_form(forms, name="main_window")
    main = forms.state.project.root / "src" / "main.py"
    rename_form(forms, lambda: main.write_text("\n" + main.read_text()))
    assert "already exists" in forms.errors[0] and forms.errors[1] == TEXT["changed_meanwhile"]
    assert forms.py.exists() and forms.moved == []


def test_rename_a_form_that_the_open_one_shows(forms):
    state = forms.state
    people = create_form(state.form_path.parent, "people")
    state.apply(ops.add_component, "FormView", state.doc.form.id, 0)
    state.apply(ops.set_prop, state.doc.form.children[0].id, "form", "people")
    forms.answers.append(TEXT["rename"])
    asyncio.run(forms.sync.rename_form(None, people, "customers"))
    assert forms.errors == []
    assert state.doc.form.children[0].props["form"] == "customers" and not state.dirty
    saved, change = [text.value for text in forms.asked[0][0].content.controls[-2:]]
    assert saved == TEXT["saved_first"].format(names="main_window.pydeiform")
    assert change == TEXT["form_view_changes"].format(name="main_window")
