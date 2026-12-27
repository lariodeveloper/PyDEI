"""The project settings (spec 2026-12-27-project-settings)."""

import tomllib

import pytest

from pydei.core import load_form
from pydei.designer import create_form, create_project, load_project
from pydei.designer.code import CodeEditError
from pydei.designer.project import ProjectError
from pydei.designer.settings import (
    AppInfo,
    importers,
    libraries_in,
    library_commands,
    plan_main_form,
    read_app_info,
    write_app_info,
)


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    return root


def write(root, text: str) -> None:
    (root / "pyproject.toml").write_bytes(text.encode("utf-8"))


def read(root) -> str:
    return (root / "pyproject.toml").read_bytes().decode("utf-8")


HEAD = '[project]\nname = "app"\nversion = "0.1.0" # mine\n\n[tool.pydei]\nmain_form = "f"\n'


def test_info_of_a_project_with_only_a_name(root):
    write(root, HEAD)
    assert read_app_info(root) == AppInfo("app", "0.1.0", "", "", "")


def test_only_what_changed_is_written(root):
    write(root, HEAD)
    old = read_app_info(root)
    write_app_info(root, old, old)
    assert read(root) == HEAD
    write_app_info(root, old, AppInfo("Contas a Pagar", "1.0.0", "", "", ""))
    expected = HEAD.replace("0.1.0", "1.0.0") + '\n[tool.flet]\nproduct = "Contas a Pagar"\n'
    assert read(root) == expected


def test_all_of_it_comes_back(root):
    write(root, "\ufeff" + HEAD.replace("\n", "\r\n"))
    new = AppInfo('A "B" \\ C', "2.0", "Olá, 'mundo'", "Ação & Cia", "© 2026")
    write_app_info(root, read_app_info(root), new)
    assert read_app_info(root) == new
    text = read(root)
    assert text.startswith("\ufeff[project]\r\n") and "\n" not in text.replace("\r\n", "")
    assert tomllib.loads(text[1:])["project"]["name"] == "app"
    # a value with quotes is replaced whole, and an empty one stays empty
    write_app_info(root, new, AppInfo("D", "2.0", "", "Ação & Cia", "© 2026"))
    assert read_app_info(root) == AppInfo("D", "2.0", "", "Ação & Cia", "© 2026")


@pytest.mark.parametrize(
    "new",
    [
        AppInfo(" ", "0.1.0", "", "", ""),
        *(AppInfo("app", v, "", "", "") for v in ("", "1.x", "v1")),
    ],
)
def test_invalid_name_or_version(root, new):
    write(root, HEAD)
    with pytest.raises(ProjectError):
        write_app_info(root, read_app_info(root), new)
    assert read(root) == HEAD


def test_a_strange_version_that_did_not_change_is_not_checked(root):
    write(root, HEAD.replace("0.1.0", "strange"))
    old = read_app_info(root)
    write_app_info(root, old, AppInfo("New", "strange", "", "", ""))
    assert read_app_info(root).name == "New"


def test_what_cannot_be_edited_safely_is_left_alone(root):
    text = HEAD + '[tool]\nflet.product = "x"\n'
    write(root, text)
    with pytest.raises(ProjectError, match=r"\[tool\.flet\]"):
        write_app_info(root, read_app_info(root), AppInfo("y", "0.1.0", "", "", ""))
    assert read(root) == text


DEPS = """\
[project]
name = "app"
dependencies = ["pydei-runtime", "SQLAlchemy[asyncio]>=2", "alembic", "HTTPX ; os_name == 'nt'"]

[dependency-groups]
dev = ["pytest>=9", {include-group = "extra"}]
extra = ["pillow"]
"""


def test_libraries_in_the_project(root):
    write(root, DEPS)
    assert libraries_in(root) == {"database", "web", "tests", "images"}
    write(root, DEPS.replace('"alembic", ', ""))  # half of it
    assert "database" not in libraries_in(root)
    write(root, HEAD)
    assert libraries_in(root) == set()


def test_commands_that_change_the_libraries(root):
    write(root, DEPS.replace('"alembic", ', ""))
    assert library_commands(root, {"database", "passwords"}, {"web", "images"}) == [
        ["uv", "remove", "--frozen", "httpx"],
        ["uv", "remove", "--frozen", "--group", "extra", "pillow"],
        ["uv", "add", "--frozen", "alembic>=1.20", "cryptography>=51.0"],
    ]
    write(root, HEAD)
    assert library_commands(root, {"tests"}, set()) == [
        ["uv", "add", "--frozen", "--dev", "pytest>=9.2"]
    ]
    assert library_commands(root, set(), set()) == []


def test_files_that_import_a_library(root):
    write(root, HEAD)
    files = {
        "src/a.py": "import os, PIL.Image\n",
        "src/b.py": "def f():\n    from PIL import Image\n",
        "src/c.py": "# import PIL\nimport PILLOW\nPIL = 1\n",
        "src/d.py": "from sqlalchemy.orm import Session\n",
        ".venv/e.py": "import PIL\n",
        "notes.txt": "import PIL\n",
    }
    for name, text in files.items():
        (root / name).parent.mkdir(exist_ok=True)
        (root / name).write_text(text, "utf-8")
    (root / "src" / "bad.py").write_bytes(b"import PIL \xff\n")
    names = [p.name for p in importers(root, {"images"})]
    assert names == ["a.py", "b.py", "bad.py"]
    assert [p.name for p in importers(root, {"database"})] == ["d.py"]
    assert importers(root, set()) == []
    for name, kind in (("sales", "Chart"), ("people", "Table")):
        (root / "src" / f"{name}.pydeiform").write_text(f'{{"type": "{kind}"}}', "utf-8")
    (root / "src" / "e.py").write_text("import flet_charts\n", "utf-8")
    assert [p.name for p in importers(root, {"charts"})] == ["e.py", "sales.pydeiform"]


@pytest.fixture
def project(tmp_path, runtime):
    return create_project(tmp_path / "Cadastro Ação", "Cadastro-Acao", runtime)


def test_lines_that_start_another_form(project):
    forms = project.root / "src" / "forms"
    new = create_form(forms, "login")
    main = project.root / "src" / "main.py"
    plan = plan_main_form(project, new, main.read_text("utf-8"))
    assert plan.path == main
    assert [(e.old, e.new) for e in plan.edits] == [
        ("main_window", "login"),
        ("MainWindow", "Login"),
        ("MainWindow", "Login"),
    ]


def test_code_that_starts_the_form_in_another_way(project):
    forms = project.root / "src" / "forms"
    new = create_form(forms, "login")
    assert plan_main_form(project, new, "import app\napp.start()\n") is None
    other = create_form(forms / "more", "login")
    text = "from pydei.runtime import run\nfrom forms.main_window import MainWindow\n"
    assert plan_main_form(project, other, text) is None  # another folder
    # it already uses both
    both = text + "from forms.login import Login\nrun(MainWindow)\n"
    with pytest.raises(CodeEditError):
        plan_main_form(project, new, both)


def test_a_new_project_has_the_name_of_the_folder(tmp_path, runtime):
    made = create_project(tmp_path / "x", "Cadastro-Acao", runtime, app_name="Cadastro Ação")
    assert read_app_info(made.root).name == "Cadastro Ação"
    assert load_project(made.root).name == "Cadastro-Acao"
    assert load_form(made.main_form)[0].form.props["title"] == "Cadastro Ação"


def test_a_new_project_with_a_simple_name_has_no_product(project):
    assert "product" not in read(project.root)
    assert load_form(project.main_form)[0].form.props["title"] == "Cadastro-Acao"
