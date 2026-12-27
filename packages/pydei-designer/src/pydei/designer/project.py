"""Creation and loading of PyDEI projects and forms (spec 6.4)."""

import re
import tomllib
import unicodedata
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from pydei.core import SCHEMA_VERSION, FormDocument, FormError, Node, load_form, save_form

from .codegen import ui_path, user_path, write_ui_module
from .libraries import project_files
from .names import is_valid_form_name, ui_class_name, user_class_name

_PROJECT_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
_DEFAULT_MAIN_FORM = "src/forms/main_window.pydeiform"

_PYPROJECT = """\
[project]
name = "{name}"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydei-runtime"]

[tool.pydei]
main_form = "{main_form}"
"""

_MAIN = """\
from pydei.runtime import run

from forms.main_window import MainWindow

if __name__ == "__main__":
    run(MainWindow)
"""

_USER_CLASS = """\
from .{form}_ui import {ui}


class {user}({ui}):
    pass
"""


@dataclass(frozen=True)
class Project:
    root: Path
    name: str
    main_form: Path
    python: str | None = None


class ProjectError(Exception):
    pass


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def project_name_from_folder(path: Path) -> str:
    """A valid project name derived from the folder name ("Cadastro Ação" -> "Cadastro-Acao")."""
    ascii_name = unicodedata.normalize("NFKD", path.name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9_-]+", "-", ascii_name).strip("-_")
    if not name:
        return "app"
    return name if name[0].isalpha() else f"app-{name}"


def load_project(path: Path) -> Project | None:
    """The project in `path`, or None if it has no pyproject.toml with [tool.pydei]."""
    root = path.resolve()
    try:
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ProjectError(f"Invalid pyproject.toml: {exc}") from exc
    config = data.get("tool", {}).get("pydei")
    if config is None:
        return None
    name = data.get("project", {}).get("name", root.name)
    python = config.get("python")
    # uv would take one that starts with - as an option
    if python is not None and (not isinstance(python, str) or not python or python[0] == "-"):
        raise ProjectError('[tool.pydei] python must be a string, e.g. "3.12"')
    return Project(root, name, root / config.get("main_form", _DEFAULT_MAIN_FORM), python)


def _button(name: str, **props: object) -> Node:
    return Node(id=str(uuid.uuid4()), type="Button", name=name, props=props)


def new_form_document(
    form_name: str, type_name: str = "Form", title: str | None = None
) -> FormDocument:
    """`type_name`: "Form", or "Dialog" for one with an OK and a Cancel button."""
    title = title or " ".join(part.capitalize() for part in form_name.split("_"))
    column = Node(id=str(uuid.uuid4()), type="Column", name="column1", props={"expand": True})
    form = Node(
        id=str(uuid.uuid4()),
        type=type_name,
        name=form_name,
        props={"title": title},
        children=[column],
    )
    if type_name == "Dialog":
        column.props = {"horizontal_alignment": "stretch"}
        buttons = [
            _button("ok_button", text="OK", default=True, result="ok"),
            _button("cancel_button", text="Cancel", cancel=True),
        ]
        row = Node(id=str(uuid.uuid4()), type="Row", name="row1", children=buttons)
        row.props = {"alignment": "end"}
        form.children.append(row)
    return FormDocument(schema_version=SCHEMA_VERSION, form=form)


def check_form_name(folder: Path, name: str) -> None:
    """ProjectError unless a form of this name can be put in `folder`."""
    if not is_valid_form_name(name):
        raise ProjectError(f"Invalid form name {name!r}: use snake_case, e.g. customer_form")
    form_path = folder / f"{name}.pydeiform"
    for path in (form_path, user_path(form_path), ui_path(form_path)):
        if path.exists():
            raise ProjectError(f"{path.name} already exists")


def create_form(
    folder: Path, form_name: str, type_name: str = "Form", title: str | None = None
) -> Path:
    """Create `<form>.pydeiform`, `<form>_ui.py` and `<form>.py` in `folder`."""
    check_form_name(folder, form_name)
    form_path = folder / f"{form_name}.pydeiform"
    folder.mkdir(parents=True, exist_ok=True)
    doc = new_form_document(form_name, type_name, title)
    save_form(doc, form_path)
    write_ui_module(form_path, doc)
    user_code = _USER_CLASS.format(
        form=form_name, ui=ui_class_name(form_name), user=user_class_name(form_name)
    )
    _write(user_path(form_path), user_code)
    return form_path


def create_project(
    path: Path,
    name: str,
    runtime_dir: Path,
    gitignore: bool = False,
    libraries: Iterable[str] | None = None,
    app_name: str | None = None,
) -> Project:
    """Create a project in `path`, which must be empty or not exist: only what an app needs to
    run, or with `libraries` (keys of LIBRARIES) also the folders of a larger app.

    `runtime_dir` is the pydei-runtime package folder the project depends on (editable).
    `app_name` is what people see, which can have spaces and accents; `name` if not given.
    """
    from .environment import ensure_runtime_source, set_texts  # it imports this module

    if not _PROJECT_NAME.fullmatch(name):
        raise ProjectError(f"Invalid project name {name!r}")
    root = path.resolve()
    if root.exists() and any(root.iterdir()):
        raise ProjectError(f"Folder is not empty: {root}")
    if libraries is not None:
        for file, text in project_files(name, libraries).items():
            _write(root / file, text)
    else:
        config = _PYPROJECT.format(name=name, main_form=_DEFAULT_MAIN_FORM)
        _write(root / "pyproject.toml", config)
        _write(root / "src" / "main.py", _MAIN)
    ensure_runtime_source(root, runtime_dir)
    if gitignore:
        _write(root / ".gitignore", ".venv/\n__pycache__/\ndist/\nbuild/\n")
    if app_name and app_name != name:
        set_texts(root, {("tool.flet", "product"): app_name})
    create_form(root / "src" / "forms", "main_window", title=app_name or name)
    return Project(root, name, root / _DEFAULT_MAIN_FORM)


def list_screens(form_path: Path) -> list[str]:
    """The names of the forms that a FormView of this one can show."""
    found = []
    for path in sorted(form_path.parent.glob("*.pydeiform")):
        try:
            if path != form_path and load_form(path)[0].form.type == "Form":
                found.append(path.stem)
        except (FormError, OSError):
            pass  # it says why when it is opened
    return found


def list_forms(project: Project) -> list[Path]:
    return sorted((project.root / "src").rglob("*.pydeiform"))
