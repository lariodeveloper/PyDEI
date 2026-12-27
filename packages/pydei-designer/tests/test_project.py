import subprocess
import sys

import pytest

from pydei.core import load_form
from pydei.designer.environment import SourceResult, ensure_runtime_source
from pydei.designer.libraries import LIBRARIES
from pydei.designer.project import (
    ProjectError,
    create_form,
    create_project,
    list_forms,
    list_screens,
    load_project,
)


def test_create_and_load_project_with_spaces_and_accents(tmp_path, runtime):  # Review focus 2
    root = tmp_path / "Meus Projetos" / "Cadastro Ação"
    project = create_project(root, "cadastro", runtime)
    assert load_project(root) == project
    assert project.main_form == root / "src" / "forms" / "main_window.pydeiform"
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert files == {  # only what an app needs to run
        "pyproject.toml",
        "src/main.py",
        "src/forms/main_window.pydeiform",
        "src/forms/main_window.py",
        "src/forms/main_window_ui.py",
    }


def test_standard_project_has_the_folders_and_the_libraries(tmp_path, runtime):
    root = tmp_path / "Cadastro Ação"
    project = create_project(root, "cadastro", runtime, libraries=LIBRARIES)
    assert load_project(root) == project
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert files >= {
        "README.md",
        "src/main.py",
        "src/assets/.gitkeep",
        "src/components/__init__.py",
        "src/db/connection.py",
        "src/db/migrations/env.py",
        "src/db/models/__init__.py",
        "src/forms/main_window.pydeiform",
        "src/reports/__init__.py",
        "src/services/passwords.py",
        "tests/test_db.py",
    }
    assert not any(name.endswith(".tmpl") for name in files)
    for path in root.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert "{{" not in text and b"\r" not in path.read_bytes()
            if path.suffix == ".py":
                compile(text, str(path), "exec")
    assert ensure_runtime_source(root, runtime) is SourceResult.PRESENT


def test_the_gitignore_is_optional(tmp_path, runtime):
    root = create_project(tmp_path / "app", "app", runtime, gitignore=True).root
    assert ".venv/" in (root / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_new_form_is_valid_and_has_root_column(tmp_path):
    form = create_form(tmp_path, "customer_form")
    doc, warnings = load_form(form)
    assert warnings == []
    assert doc.form.props["title"] == "Customer Form"
    assert doc.form.children[0].type == "Column" and doc.form.children[0].props == {"expand": True}


def test_user_file_content(tmp_path):
    create_form(tmp_path, "customer_form")
    code = (tmp_path / "customer_form.py").read_text(encoding="utf-8")
    assert code == (
        "from .customer_form_ui import CustomerFormUI\n\n\n"
        "class CustomerForm(CustomerFormUI):\n    pass\n"
    )


def test_generated_project_compiles(tmp_path, runtime):
    root = tmp_path / "app"
    create_project(root, "app", runtime)
    for py in root.rglob("*.py"):
        compile(py.read_text(encoding="utf-8"), str(py), "exec")


def test_errors(tmp_path, runtime):
    create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "MainWindow")
    with pytest.raises(ProjectError):
        create_project(tmp_path, "x", runtime)  # folder not empty
    with pytest.raises(ProjectError):
        create_project(tmp_path / "new", "1-bad name", runtime)


def test_load_project_without_tool_pydei(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "x"\n', encoding="utf-8")
    assert load_project(tmp_path) is None
    assert load_project(tmp_path / "missing") is None


def test_load_project_with_invalid_toml(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pydei\n", encoding="utf-8")
    with pytest.raises(ProjectError):
        load_project(tmp_path)


def test_load_project_defaults(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pydei]\n", encoding="utf-8")
    project = load_project(tmp_path)
    assert project.name == tmp_path.name
    assert project.main_form == tmp_path / "src" / "forms" / "main_window.pydeiform"
    assert project.python is None


def test_list_forms(tmp_path, runtime):
    project = create_project(tmp_path / "app", "app", runtime)
    create_form(project.root / "src" / "forms", "about")
    assert [p.name for p in list_forms(project)] == ["about.pydeiform", "main_window.pydeiform"]


def test_project_name_from_folder(tmp_path):
    from pydei.designer.project import project_name_from_folder

    assert project_name_from_folder(tmp_path / "Studio Teste") == "Studio-Teste"
    assert project_name_from_folder(tmp_path / "Cadastro Ação") == "Cadastro-Acao"
    assert project_name_from_folder(tmp_path / "2024 app") == "app-2024-app"
    assert project_name_from_folder(tmp_path / "###") == "app"


def test_create_project_adds_runtime_source(tmp_path, runtime):
    project = create_project(tmp_path / "app", "app", runtime)
    text = (project.root / "pyproject.toml").read_text(encoding="utf-8")
    assert '[tool.uv.sources]\npydei-runtime = { path = "../ws/packages/pydei-runtime"' in text
    assert ensure_runtime_source(project.root, runtime) is SourceResult.PRESENT


def test_load_project_reads_python(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[tool.pydei]\npython = "3.12"\n', encoding="utf-8")
    assert load_project(tmp_path).python == "3.12"


@pytest.mark.parametrize("python", ["3.12", '""', '"--offline"'])
def test_load_project_rejects_what_is_not_a_python_version(tmp_path, python):
    text = f"[tool.pydei]\npython = {python}\n"
    (tmp_path / "pyproject.toml").write_text(text, encoding="utf-8")
    with pytest.raises(ProjectError, match="must be a string"):
        load_project(tmp_path)


@pytest.mark.parametrize("command", [["check", "--select", "E,F,I,UP,B"], ["format", "--check"]])
def test_new_project_passes_ruff(tmp_path, runtime, command):
    root = tmp_path / "app"
    create_project(root, "app", runtime)
    ruff = [sys.executable, "-m", "ruff", *command, "--isolated", "--no-cache", "."]
    result = subprocess.run(ruff, cwd=root, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_new_dialog_has_ok_and_cancel(tmp_path):
    doc, warnings = load_form(create_form(tmp_path, "edit_customer", "Dialog"))
    assert warnings == [] and doc.form.type == "Dialog"
    assert doc.form.props == {"title": "Edit Customer"}
    column, row = doc.form.children
    assert column.props == {"horizontal_alignment": "stretch"} and row.props == {"alignment": "end"}
    assert {b.name: b.props for b in row.children} == {
        "ok_button": {"text": "OK", "default": True, "result": "ok"},
        "cancel_button": {"text": "Cancel", "cancel": True},
    }
    assert "(Dialog)" in (tmp_path / "edit_customer_ui.py").read_text(encoding="utf-8")


def test_the_forms_a_view_can_show(tmp_path):
    for name in ("main", "people", "bills"):
        create_form(tmp_path, name)
    create_form(tmp_path, "ask", "Dialog")
    (tmp_path / "broken.pydeiform").write_text("{", encoding="utf-8")
    assert list_screens(tmp_path / "main.pydeiform") == ["bills", "people"]
