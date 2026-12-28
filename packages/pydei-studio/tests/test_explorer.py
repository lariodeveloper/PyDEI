"""Explorer flows with a fake page and dialogs (spec 2026-12-24-quick-fixes)."""

import asyncio
from types import SimpleNamespace

import pytest

from pydei.designer import create_form, create_project
from pydei.studio import explorer
from pydei.studio.editor_area import EditorArea
from pydei.studio.environment import find_runtime_dir
from pydei.studio.explorer import Explorer
from pydei.studio.state import StudioState


@pytest.mark.parametrize("target", ["src/models/a.py", "src/models"])
@pytest.mark.parametrize("dirty", [True, False])
def test_delete_warns_about_unsaved_tabs(tmp_path, monkeypatch, target, dirty):
    asked: list = []

    async def ask(page, title, message):
        asked.append(message)
        return False

    monkeypatch.setattr(explorer, "ask", ask)
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    root = project.root
    (root / "src" / "models").mkdir()
    (root / "src" / "models" / "a.py").write_text("x = 1\n", encoding="utf-8")
    page = SimpleNamespace(theme_mode=None, platform_brightness=None, update=lambda: None)
    editor = EditorArea(page)
    editor.tabs.open(root / "src" / "models" / "a.py", preview=False)
    editor.tabs.open(root / "src" / "main.py", preview=False)
    editor.tabs.set_dirty(root / "src" / "main.py", True)  # not deleted: never mentioned
    editor.tabs.set_dirty(root / "src" / "models" / "a.py", dirty)
    studio = SimpleNamespace(state=StudioState(project), editor=editor)
    asyncio.run(Explorer(studio, page, None, None, None).delete(root / target))
    [message] = asked
    assert ("unsaved changes" in message) is dirty
    assert "main.py" not in message


# Redesign (spec 2026-12-24-main-window-redesign)


@pytest.fixture
def tree(tmp_path):
    """An Explorer over a new project, with a real EditorArea that has no client."""
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    (project.root / "src" / "services").mkdir()
    page = SimpleNamespace(
        theme_mode=None, platform_brightness=None, update=lambda: None, run_task=lambda *a: None
    )
    editor = EditorArea(page)
    editor.root = project.root
    studio = SimpleNamespace(state=StudioState(project), editor=editor)
    view = Explorer(studio, page, None, None, None)
    editor.on_tabs = view.sync
    return view, editor, project.root


def _open(editor, path):
    editor.tabs.open(path, preview=False)
    editor._redraw()


def test_generated_file_is_nested_under_its_form(tree):
    view, _, root = tree
    forms = root / "src" / "forms"
    names = [p.name for p in view.shown if p.parent == forms]
    assert names == ["main_window.py", "main_window.pydeiform"]
    view.toggle(forms / "main_window.pydeiform")
    names = [p.name for p in view.shown if p.parent == forms]
    assert names == ["main_window.py", "main_window.pydeiform", "main_window_ui.py"]


def test_sync_selects_the_active_tab(tree):
    view, editor, root = tree
    path = root / "src" / "services" / "a.py"
    path.write_text("", encoding="utf-8")
    assert path not in view.shown
    _open(editor, path)
    assert view.selected == path and path in view.shown


def test_sync_opens_the_form_of_a_generated_file(tree):
    view, editor, root = tree
    path = root / "src" / "forms" / "main_window_ui.py"
    _open(editor, path)
    assert view.selected == path and path in view.shown


def test_sync_ignores_library_files(tree, tmp_path):
    view, editor, root = tree
    _open(editor, root / "src" / "main.py")
    _open(editor, tmp_path / "lib.py")
    assert view.selected == root / "src" / "main.py"


def test_changed_files_are_marked(tree):
    view, editor, root = tree
    main = root / "src" / "main.py"
    _open(editor, main)
    assert view.changed == set()
    editor.tabs.set_dirty(main, True)
    editor._redraw()
    assert view.changed == {main}
    state = view.studio.state
    state.open_form(state.project.main_form)
    state.dirty = True
    state._notify()
    assert view.changed == {main, state.project.main_form}


def test_scripts_to_run(tree):
    view, _, root = tree
    for name in ("src/tool.py", "src/services/__init__.py"):
        (root / name).write_text("", encoding="utf-8")
    refreshed: list = []
    view.on_refreshed = lambda: refreshed.append(True)
    view.refresh()
    assert view.scripts == [root / "src" / "main.py", root / "src" / "tool.py"]
    assert refreshed == [True]


@pytest.mark.parametrize(
    "name, icon",
    [
        ("a.py", "CODE"),
        ("f.pydeiform", "DASHBOARD_OUTLINED"),
        ("logo.PNG", "IMAGE_OUTLINED"),
        ("pyproject.toml", "SETTINGS_OUTLINED"),
        (".gitignore", "SETTINGS_OUTLINED"),
        ("README.md", "ARTICLE_OUTLINED"),
        ("data.bin", "INSERT_DRIVE_FILE_OUTLINED"),
    ],
)
def test_file_icon(name, icon):
    assert explorer.file_icon(name) == getattr(explorer.ft.Icons, icon)


def test_rename_a_form_asks_for_its_name(tree, monkeypatch):
    view, _, root = tree
    asked, form = [], root / "src" / "forms" / "main_window.pydeiform"

    async def ask_text(page, title, label, value, ok):
        asked.append(value)
        return "home"

    async def rename_form(page, path, name):
        asked.append((path, name))

    monkeypatch.setattr(explorer, "ask_text", ask_text)
    view.studio.sync = SimpleNamespace(rename_form=rename_form)
    asyncio.run(view.rename(form.with_name("main_window_ui.py")))
    assert asked == ["main_window", (form, "home")]
    view.expanded.add(form)
    view.form_renamed(form, form.with_name("home.pydeiform"))
    assert view.selected == form.with_name("home.pydeiform") and view.selected in view.expanded


def test_delete_that_stops_half_way(tree, monkeypatch):
    view, _, root = tree
    form = create_form(root / "src" / "forms", "login")
    state = view.studio.state
    state.open_form(form)
    gone, messages, real = [], [], state.delete_path

    async def ask(*args):
        return True

    async def on_deleted(paths):
        gone.extend(paths)

    def trash(path):
        if not path.endswith(".pydeiform"):
            raise OSError("in use")

    monkeypatch.setattr(explorer, "ask", ask)
    monkeypatch.setattr(explorer, "show_message", lambda page, text: messages.append(text))
    monkeypatch.setattr(state, "delete_path", lambda path: real(path, trash))
    view.on_deleted = on_deleted
    asyncio.run(view.delete(form))
    assert gone == [form] and state.form_path is None
    assert "login.py, login_ui.py" in messages[0]


# Following the disk, and moving (spec 2026-12-26-session-explorer)


def test_changes_made_outside(tree):
    view, _, root = tree
    refreshed = []
    view.on_refreshed = lambda: refreshed.append(1)
    view.check_disk()
    assert refreshed == []  # nothing changed: not drawn again
    (root / "src" / "new.py").write_text("", "utf-8")
    view.check_disk()
    assert refreshed == [1] and root / "src" / "new.py" in view.shown


def _moving(view, monkeypatch, yes=True):
    asked, moved, shown = [], [], []

    async def ask(page, title, message, *buttons):
        asked.append(message)
        return yes

    async def on_renamed(old, new):
        moved.append((old.name, new.parent.name))

    monkeypatch.setattr(explorer, "ask", ask)
    monkeypatch.setattr(explorer, "show_message", lambda page, text: shown.append(text))
    view.on_renamed = on_renamed
    return asked, moved, shown


def test_move_a_file(tree, monkeypatch):
    view, _, root = tree
    asked, moved, _ = _moving(view, monkeypatch)
    path, folder = root / "src" / "a.txt", root / "src" / "services"
    path.write_text("", "utf-8")
    asyncio.run(view.move(path, folder))
    assert moved == [("a.txt", "services")]
    assert view.selected == folder / "a.txt" and folder / "a.txt" in view.shown
    assert "a.txt" in asked[0] and "imports" not in asked[0]


def test_move_a_form_and_its_changes(tree, monkeypatch):
    view, _, root = tree
    asked, moved, shown = _moving(view, monkeypatch)
    state, folder = view.studio.state, root / "src" / "services"
    form = create_form(root / "src" / "forms", "other")
    state.open_form(form)
    state.dirty = True
    asyncio.run(view.move(form.with_name("other.py"), folder))
    assert shown == ["Save the form first"] and form.exists()
    state.dirty = False
    asyncio.run(view.move(form.with_name("other.py"), folder))
    assert state.form_path == folder / "other.pydeiform" and state.form_path.exists()
    assert len(moved) == 3 and "imports" in asked[-1]


def test_move_a_folder_keeps_it_open(tree, monkeypatch):
    view, _, root = tree
    _moving(view, monkeypatch)
    old = root / "src" / "services"
    (old / "in").mkdir()
    (old / "in" / "a.py").write_text("", "utf-8")
    view.expanded |= {old, old / "in"}
    asyncio.run(view.move(old, root))
    assert root / "services" / "in" / "a.py" in view.shown


def test_move_cancelled_or_refused(tree, monkeypatch):
    view, _, root = tree
    path = root / "src" / "a.txt"
    path.write_text("", "utf-8")
    asked, moved, _ = _moving(view, monkeypatch, yes=False)
    asyncio.run(view.move(path, root / "src" / "services"))
    assert asked and path.exists()
    asked, moved, shown = _moving(view, monkeypatch)
    asyncio.run(view.move(root / "src" / "main.py", root / "src" / "services"))
    assert "needed to run" in shown[0] and moved == []


def test_where_a_drop_goes(tree):
    view, _, root = tree
    src = root / "src"
    assert view.can_drop(src / "main.py", src / "services")
    assert not view.can_drop(src / "main.py", src)  # it is there
    assert not view.can_drop(src, src / "services")  # inside itself
    assert not view.can_drop(src, src)


# Keyboard and new files (spec 2026-12-27-explorer-tabs)


@pytest.fixture
def opened(tree):
    """The tree, with what it opened: (path, to edit)."""
    view, _, root = tree
    calls: list = []

    async def on_open_file(path, edit=False):
        calls.append((path, edit))

    view.on_open_file = on_open_file
    return view, root, calls


def _name(monkeypatch, name):
    async def ask_text(page, title, label, value="", ok=""):
        return name

    monkeypatch.setattr(explorer, "ask_text", ask_text)


def test_a_new_file_opens_to_edit(opened, monkeypatch):
    view, root, calls = opened
    _name(monkeypatch, "users.py")
    asyncio.run(view.new_item(False, root / "src" / "services"))
    assert calls == [(root / "src" / "services" / "users.py", True)]


def test_a_new_folder_opens_nothing(opened, monkeypatch):
    view, root, calls = opened
    _name(monkeypatch, "reports")
    asyncio.run(view.new_item(True, root / "src"))
    assert calls == [] and (root / "src" / "reports").is_dir()


def test_the_second_quick_click_goes_to_the_text(opened):
    view, root, calls = opened
    path = root / "src" / "main.py"
    asyncio.run(view.click(path))
    asyncio.run(view.click(path))
    assert calls == [(path, False), (path, True)]


def test_f2_renames_only_with_the_focus_in_the_explorer(opened, monkeypatch):
    view, root, _ = opened
    path = root / "src" / "services" / "a.py"
    path.write_text("", encoding="utf-8")
    _name(monkeypatch, "b.py")
    view.toggle(path.parent)
    renamed: list = []

    async def on_renamed(old, new):
        renamed.append((old, new))

    view.on_renamed = on_renamed
    assert not asyncio.run(view.press("F2"))  # nothing selected
    view.selected = path
    assert not asyncio.run(view.press("F2"))  # the focus is elsewhere
    view.focused = True
    assert not asyncio.run(view.press("F3"))
    assert asyncio.run(view.press("F2"))
    assert renamed == [(path, path.with_name("b.py"))]
