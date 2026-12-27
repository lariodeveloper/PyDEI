"""Rename a form with everything that names it (spec 2026-12-26-rename-forms)."""

import tomllib
from pathlib import Path

import pytest

from pydei.core import load_form, save_form
from pydei.designer import (
    CodeEditError,
    ProjectError,
    RunConfig,
    create_form,
    create_project,
    form_rename,
    generate_ui_module,
    load_project,
    ops,
    plan_form_rename,
    rename_form,
    save_run_configs,
)
from pydei.designer.code import apply_edits
from pydei.designer.environment import set_main_form

RUNTIME = Path(__file__).parents[2] / "pydei-runtime"


@pytest.fixture
def project(tmp_path):
    return create_project(tmp_path / "app", "app", RUNTIME)


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def rename(project, name="home", form=None):
    return rename_form(project, plan_form_rename(project, form or project.main_form, name))


def test_rename_the_main_form(project):
    root, forms = project.root, project.main_form.parent
    doc, _ = load_form(project.main_form)
    doc.form.events = {"on_load": "on_main_window_load", "on_close": "leave"}
    save_form(doc, project.main_form)
    user = forms / "main_window.py"
    code = """\
from .main_window_ui import MainWindowUI


class MainWindow(MainWindowUI):  # MainWindow
    def on_main_window_load(self, event):
        super(MainWindow, self).__init__()

    def leave(self, event): ...
"""
    user.write_bytes(b"\xef\xbb\xbf" + code.replace("\n", "\r\n").encode())
    save_run_configs(root, [RunConfig("form", file="src/forms/main_window.py"), RunConfig("app")])
    before = files(root)
    new = rename(project)
    after = files(root)

    assert new == load_project(root) and new.main_form == forms / "home.pydeiform"
    assert set(before) - set(after) == {
        f"src/forms/main_window{end}" for end in (".py", ".pydeiform", "_ui.py")
    }
    expected = """\
from .home_ui import HomeUI


class Home(HomeUI):  # MainWindow
    def on_home_load(self, event):
        super(Home, self).__init__()

    def leave(self, event): ...
"""
    assert after["src/forms/home.py"] == b"\xef\xbb\xbf" + expected.replace("\n", "\r\n").encode()
    assert b"from forms.home import Home\n" in after["src/main.py"]
    assert b"run(Home)" in after["src/main.py"]
    doc, issues = load_form(new.main_form)
    assert (doc.form.name, doc.form.props["title"], issues) == ("home", "app", [])
    assert doc.form.events == {"on_load": "on_home_load", "on_close": "leave"}
    assert after["src/forms/home_ui.py"].decode() == generate_ui_module(doc, "home")
    data = tomllib.loads(after["pyproject.toml"].decode())["tool"]["pydei"]
    assert [run.get("file") for run in data["run"]] == ["src/forms/home.py", "src/main.py"]


def test_rename_another_form_leaves_the_project_file(project):
    form = create_form(project.main_form.parent, "login", "Dialog")
    before = files(project.root)
    plan = plan_form_rename(project, form, "sign_in")
    assert not plan.config
    assert rename_form(project, plan) == project
    after = files(project.root)
    assert after["pyproject.toml"] == before["pyproject.toml"]
    assert after["src/main.py"] == before["src/main.py"]
    assert b"class SignIn(SignInUI):" in after["src/forms/sign_in.py"]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (
            "from forms.login import Login as L\nL()\nLogin",
            "from forms.sign import Sign as L\nL()\nLogin",
        ),
        ("from .login import Login, x\nLogin(Login=1)", "from .sign import Sign, x\nSign(Login=1)"),
        ("from .login import *\nLogin()", "from .sign import *\nSign()"),
        ("from .other import *\nLogin(); login()", None),
        (
            "from . import login\nlogin.Login.x\nlogin.go()",
            "from . import sign\nsign.Sign.x\nsign.go()",
        ),
        (
            "from forms import (a, login as m)\nm.Login\nlogin",
            "from forms import (a, sign as m)\nm.Sign\nlogin",
        ),
        ("import forms.login\nforms.login.Login()", "import forms.sign\nforms.sign.Sign()"),
        ("import os, forms.login as w\nw.Login\nw.b", "import os, forms.sign as w\nw.Sign\nw.b"),
        ("import src.forms.login", "import src.forms.sign"),
        (
            "def f():\n    from .login import Login\n    Login()",
            "def f():\n    from .sign import Sign\n    Sign()",
        ),
        ("from .login_ui import LoginUI\nLoginUI", "from .sign_ui import SignUI\nSignUI"),
        ("x.Login\nf().login.Login\nlogin = 1  # login", None),
        ("from ..forms.login import Login", "from ..forms.sign import Sign"),
        ("from .login import helper as Sign\nSign()", "from .sign import helper as Sign\nSign()"),
    ],
)
def test_uses_in_another_file(project, code, expected):
    form = create_form(project.main_form.parent, "login")
    path = form.with_name("user.py")
    path.write_text(code, encoding="utf-8")
    plan = plan_form_rename(project, form, "sign")
    [found] = [f for f in plan.files if f.path == path] or [None]
    assert (apply_edits(code, found.edits) if found else None) == expected


def test_a_module_in_the_project_folder_by_its_plain_name(project):
    form = create_form(project.root / "src", "login")
    (project.root / "src" / "main.py").write_text("import login\nlogin.Login()\n")
    rename(project, "sign", form)
    assert (project.root / "src" / "main.py").read_text() == "import sign\nsign.Sign()\n"


@pytest.mark.parametrize("line", ["Home = 1", "from x import Home"])
def test_a_name_already_used(project, line):
    main = project.root / "src" / "main.py"
    main.write_text(main.read_text() + line + "\n")
    with pytest.raises(CodeEditError, match="main.py already uses the name Home"):
        plan_form_rename(project, project.main_form, "home")


def test_unsaved_text_wins_and_files_that_do_not_count(project):
    main, bad = project.root / "src" / "main.py", project.root / "src" / "bad.py"
    bad.write_bytes(b"\xff")
    text = "from forms.main_window import MainWindow as M\n"
    plan = plan_form_rename(project, project.main_form, "home", {main: text, bad: "x"})
    assert {f.path.name: len(f.edits) for f in plan.files} == {"main.py": 2, "main_window.py": 4}
    bad.write_bytes(b"\xff main_window")
    with pytest.raises(CodeEditError, match="bad.py is not UTF-8"):
        plan_form_rename(project, project.main_form, "home")


@pytest.mark.parametrize("name", ["Home", "main_window", "class"])
def test_invalid_names(project, name):
    with pytest.raises(ProjectError):
        plan_form_rename(project, project.main_form, name)


def test_form_without_code(project):
    form = create_form(project.main_form.parent, "login")
    form.with_name("login.py").unlink()
    rename(project, "sign", form)
    assert not form.with_name("sign.py").exists() and form.with_name("sign_ui.py").exists()


def test_form_with_empty_code(project):
    form = create_form(project.main_form.parent, "login")
    form.with_name("login.py").write_text("# mine")
    rename(project, "sign", form)
    assert form.with_name("sign.py").read_text() == "# mine"
    assert not form.with_name("login.py").exists()


@pytest.mark.parametrize("step", ["save_form", "write_ui_module", "set_main_form"])
def test_a_failure_puts_everything_back(project, monkeypatch, step):
    before = files(project.root)

    def fail(*args):
        raise PermissionError("in use")

    monkeypatch.setattr(form_rename, step, fail)
    with pytest.raises(PermissionError):
        rename(project)
    assert files(project.root) == before


def test_a_failure_to_put_back_says_which(project, monkeypatch):
    def fail(*args):
        main = project.root / "src" / "main.py"
        main.unlink()
        main.mkdir()
        raise PermissionError("in use")

    monkeypatch.setattr(form_rename, "set_main_form", fail)
    with pytest.raises(ProjectError, match="in use. Could not restore: main.py"):
        rename(project)
    assert (project.main_form.with_name("home.py")).exists()


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("main_form = 'a' # mine", 'main_form = "b" # mine'),
        ("", 'main_form = "b"'),
    ],
)
def test_set_main_form(tmp_path, line, expected):
    file = tmp_path / "pyproject.toml"
    file.write_text(f"[tool.pydei]\n{line}\n[x]\n")
    set_main_form(tmp_path, "b")
    assert expected in file.read_text().split("\n") and file.read_text().endswith("[x]\n")


def test_set_main_form_refuses_what_it_cannot_edit(tmp_path):
    file = tmp_path / "pyproject.toml"
    file.write_text('[tool.pydei]\n"main_form" = "a"\n')
    with pytest.raises(ProjectError, match="safely"):
        set_main_form(tmp_path, "b")


def test_the_forms_that_show_it(project):
    folder = project.main_form.parent
    create_form(folder, "customers")
    create_form(folder, "bills")
    main, _ = load_form(project.main_form)
    view = ops.add_component(main, "FormView", main.form.children[0].id, 0)
    assert view.props == {"expand": True}
    view.props["form"] = "customers"
    save_form(main, project.main_form)
    plan = plan_form_rename(project, folder / "customers.pydeiform", "people")
    assert plan.views == [project.main_form]
    rename_form(project, plan)
    main, _ = load_form(project.main_form)
    assert main.form.children[0].children[0].props["form"] == "people"
    assert plan_form_rename(project, folder / "bills.pydeiform", "debts").views == []
