import pytest

from pydei.core import load_form
from pydei.designer.project import (
    ProjectError,
    create_form,
    create_project,
    list_forms,
    load_project,
)


def test_create_and_load_project_with_spaces_and_accents(tmp_path):  # Review focus 2
    root = tmp_path / "Meus Projetos" / "Cadastro Ação"
    project = create_project(root, "cadastro")
    assert load_project(root) == project
    assert project.main_form == root / "src" / "forms" / "main_window.pydeiform"
    for rel in [
        "pyproject.toml",
        ".gitignore",
        "README.md",
        "src/main.py",
        "src/assets",
        "src/models",
        "src/services",
        "tests",
        "src/forms/main_window.py",
        "src/forms/main_window_ui.py",
    ]:
        assert (root / rel).exists(), rel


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


def test_generated_project_compiles(tmp_path):
    root = tmp_path / "app"
    create_project(root, "app")
    for py in root.rglob("*.py"):
        compile(py.read_text(encoding="utf-8"), str(py), "exec")


def test_errors(tmp_path):
    create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "main_window")
    with pytest.raises(ProjectError):
        create_form(tmp_path, "MainWindow")
    with pytest.raises(ProjectError):
        create_project(tmp_path, "x")  # folder not empty
    with pytest.raises(ProjectError):
        create_project(tmp_path / "new", "1-bad name")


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


def test_list_forms(tmp_path):
    project = create_project(tmp_path / "app", "app")
    create_form(project.root / "src" / "forms", "about")
    assert [p.name for p in list_forms(project)] == ["about.pydeiform", "main_window.pydeiform"]


def test_project_name_from_folder(tmp_path):
    from pydei.designer.project import project_name_from_folder

    assert project_name_from_folder(tmp_path / "Studio Teste") == "Studio-Teste"
    assert project_name_from_folder(tmp_path / "Cadastro Ação") == "Cadastro-Acao"
    assert project_name_from_folder(tmp_path / "2024 app") == "app-2024-app"
    assert project_name_from_folder(tmp_path / "###") == "app"
