"""Project > Project Settings… (spec 2026-12-27-project-settings)."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from pydei.core import load_form
from pydei.designer import create_form, create_project, libraries_in, load_project, read_app_info
from pydei.studio import project_settings
from pydei.studio.app_icon import icon_path
from pydei.studio.environment import find_runtime_dir
from pydei.studio.project_settings import SettingsDialog, open_settings
from pydei.studio.state import StudioState
from pydei.studio.strings import TEXT


class Page:
    def __init__(self) -> None:
        self.installs = []

    def show_dialog(self, dialog) -> None:
        self.dialog = dialog

    def pop_dialog(self) -> None:
        self.dialog = None

    def update(self) -> None:
        pass

    def run_task(self, action, *args) -> None:
        self.installs.append(args)


class Case:
    def __init__(self, root, monkeypatch) -> None:
        self.root, self.page = root, Page()
        self.state = StudioState(load_project(root))
        self.main = root / "src" / "main.py"
        editor = SimpleNamespace(
            tabs=SimpleNamespace(find=lambda path: None), check_disk=AsyncMock(), save=AsyncMock()
        )
        self.studio = SimpleNamespace(state=self.state, editor=editor, files_changed=lambda: None)
        self.ask = AsyncMock(return_value=True)
        self.choose = AsyncMock(return_value=0)
        monkeypatch.setattr(project_settings, "ask", self.ask)
        monkeypatch.setattr(project_settings, "choose", self.choose)
        shown = SettingsDialog.show
        monkeypatch.setattr(
            SettingsDialog, "show", lambda d: (setattr(self, "dialog", d), shown(d))
        )

    def open(self, locked=None) -> SettingsDialog:
        asyncio.run(open_settings(self.page, self.studio, locked, None))
        return self.dialog

    def save(self) -> bool:
        """Whether the window closed."""
        asyncio.run(self.dialog.on_save())
        return self.page.dialog is None

    def title(self, form="main_window"):
        return load_form(self.root / f"src/forms/{form}.pydeiform")[0].form.props["title"]


@pytest.fixture
def case(tmp_path, monkeypatch):
    project = create_project(
        tmp_path / "app", "app", find_runtime_dir(), libraries={"web", "database"}
    )
    return Case(project.root, monkeypatch)


def files(root):
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_save_without_changes_writes_nothing(case):
    before = files(case.root)
    dialog = case.open()
    assert {k for k, box in dialog.boxes.items() if box.value} == {"database", "folders", "web"}
    assert case.save() and files(case.root) == before and case.page.installs == []


def test_cancel_writes_nothing(case):
    before = files(case.root)
    dialog = case.open()
    dialog.fields["name"].value = "Other"
    dialog.cancel()
    assert case.page.dialog is None and files(case.root) == before


def test_the_title_follows_the_name(case):
    dialog = case.open()
    dialog.fields["name"].value = " Contas a Pagar "
    dialog.fields["company"].value = 'Ação "X"'
    assert case.save()
    info = read_app_info(case.root)
    assert (info.name, info.company, case.title()) == (
        "Contas a Pagar",
        'Ação "X"',
        "Contas a Pagar",
    )
    assert load_project(case.root).name == "app"  # where the data of the app is


@pytest.mark.parametrize("dirty", [False, True])
def test_the_title_of_the_form_that_is_open(case, dirty):
    state = case.state
    state.open_form(state.project.main_form)
    if dirty:
        state.add("Button")
    case.open().fields["name"].value = "New"
    assert case.save()
    assert state.doc.form.props["title"] == "New"
    assert state.dirty is dirty  # what was not saved still is not
    assert case.title() == ("app" if dirty else "New")


def test_a_title_of_its_own_stays(case):
    case.open().fields["name"].value = "One"
    assert case.save()
    case.state.open_form(case.state.project.main_form)
    form = case.state.doc.form.id
    case.state.apply(project_settings.ops.set_props, "title", {form: "Mine"})
    case.state.save()
    case.open().fields["name"].value = "Two"
    assert case.save() and case.title() == "Mine"


def test_an_error_keeps_the_window_open(case):
    dialog = case.open()
    dialog.fields["version"].value = "abc"
    assert not case.save()
    assert dialog.error.visible and "abc" in dialog.error.value


def test_another_main_form(case):
    forms = case.root / "src" / "forms"
    create_form(forms, "login")
    create_form(forms, "question", "Dialog")
    (forms / "broken.pydeiform").write_text("{", "utf-8")
    dialog = case.open()
    assert [o.key for o in dialog.main_form.options] == [
        "src/forms/main_window.pydeiform",
        "src/forms/login.pydeiform",
    ]
    dialog.main_form.value = "src/forms/login.pydeiform"
    code = case.main.read_text("utf-8")
    case.choose.return_value = 1  # Cancel
    assert not case.save() and case.main.read_text("utf-8") == code
    case.choose.return_value = 0
    assert case.save()
    assert "from forms.login import Login" in case.main.read_text("utf-8")
    assert "run(Login)" in case.main.read_text("utf-8")
    assert case.state.project.main_form == forms / "login.pydeiform"
    assert load_project(case.root).main_form == forms / "login.pydeiform"


def test_a_main_py_that_pydei_does_not_know(case):
    create_form(case.root / "src" / "forms", "login")
    case.main.write_text("import app\n", "utf-8")
    dialog = case.open()
    dialog.main_form.value = "src/forms/login.pydeiform"
    case.ask.return_value = False
    assert not case.save()
    case.ask.return_value = True
    assert case.save()
    assert case.main.read_text("utf-8") == "import app\n"
    assert load_project(case.root).main_form.stem == "login"


def test_icon(case, tmp_path):
    source, bad = tmp_path / "a.png", tmp_path / "b.png"
    Image.new("RGB", (64, 64), "red").save(source)
    bad.write_text("x", "utf-8")
    dialog = case.open()
    assert dialog.remove_button.disabled
    dialog._pick = AsyncMock(return_value=bad)
    asyncio.run(dialog.choose_icon())
    assert dialog.error.visible and dialog.icon is None
    dialog._pick = AsyncMock(return_value=source)
    asyncio.run(dialog.choose_icon())
    assert not dialog.error.visible and not dialog.remove_button.disabled
    assert not icon_path(case.root).exists()  # not before Save
    assert case.save() and icon_path(case.root).read_bytes() == dialog.icon
    case.open().remove_icon()
    assert case.save() and not icon_path(case.root).exists()


def test_libraries(case):
    dialog = case.open()
    dialog.boxes["web"].value = False
    dialog.boxes["pdf"].value = True
    assert case.save()
    assert not case.ask.called  # nothing imports httpx
    assert case.page.installs == [({"pdf"}, {"web"})]
    assert libraries_in(case.root) == {"database", "folders", "web"}  # the install changes it


def test_a_library_still_in_use(case):
    case.open().boxes["database"].value = False
    case.ask.return_value = False
    assert not case.save() and case.page.installs == []
    assert "src/db/connection.py" in case.ask.call_args.args[2]
    case.ask.return_value = True
    assert case.save() and case.page.installs == [(set(), {"database"})]


def test_locked_libraries(case):
    dialog = case.open(locked=TEXT["libraries_restricted"])
    assert all(box.disabled for box in dialog.boxes.values())
    assert dialog.libraries_text.value == TEXT["libraries_restricted"]


def test_a_second_click_on_save(case):
    dialog = case.open()
    dialog._saving = True
    assert not case.save()
