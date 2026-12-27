"""What the Project Settings window shows and changes (spec 2026-12-27-project-settings)."""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from .environment import _read_config, set_texts
from .files import list_tree
from .form_rename import FileEdits, _python_files, form_name_edits
from .libraries import LIBRARIES
from .project import Project, ProjectError

_VERSION = re.compile(r"\d+(\.\d+)*((a|b|rc)\d+)?(\.post\d+)?(\.dev\d+)?")
_PACKAGE = re.compile(r"[A-Za-z0-9._-]+")
_MODULES = {"pillow": "PIL", "flet-charts": "flet_charts"}  # imported by another name
_PLACES = {
    "name": ("tool.flet", "product"),  # where `flet build` looks
    "version": ("project", "version"),
    "description": ("project", "description"),
    "company": ("tool.flet", "company"),
    "copyright": ("tool.flet", "copyright"),
}


@dataclass(frozen=True)
class AppInfo:
    name: str
    version: str
    description: str
    company: str
    copyright: str


def read_app_info(root: Path) -> AppInfo:
    config = _read_config(root / "pyproject.toml")[3]
    tables = {
        "project": config.get("project", {}),
        "tool.flet": config.get("tool", {}).get("flet", {}),
    }
    found = {name: str(tables[table].get(key, "")) for name, (table, key) in _PLACES.items()}
    found["name"] = found["name"] or tables["project"].get("name", root.name)
    return AppInfo(**found)


def write_app_info(root: Path, old: AppInfo, new: AppInfo) -> None:
    """Write what changed. The `name` of [project] never does: the folder of the app's data
    depends on it."""
    changed = {name: v for name, v in vars(new).items() if v != getattr(old, name)}
    if not changed.get("name", "x").strip():
        raise ProjectError("The app needs a name")
    if "version" in changed and not _VERSION.fullmatch(new.version):
        raise ProjectError(f"Invalid version {new.version!r}: use numbers and dots, e.g. 1.0.0")
    if changed:
        set_texts(root, {_PLACES[name]: value for name, value in changed.items()})


def _packages(root: Path) -> Iterator[tuple[str, str | None]]:
    """Each package the project asks for, and its group if it has one."""
    config = _read_config(root / "pyproject.toml")[3]
    places = {None: config.get("project", {}).get("dependencies", [])}
    for group, lines in (places | config.get("dependency-groups", {})).items():
        for line in lines:
            if isinstance(line, str) and (name := _PACKAGE.match(line)):
                yield re.sub(r"[-_.]+", "-", name[0]).lower(), group


def libraries_in(root: Path) -> set[str]:
    """The keys of LIBRARIES whose packages are all in the project."""
    found = {name for name, _ in _packages(root)}
    return {key for key, library in LIBRARIES.items() if library.packages.keys() <= found}


def library_commands(root: Path, add: Iterable[str], remove: Iterable[str]) -> list[list[str]]:
    """The uv commands that change pyproject.toml. They install nothing: `uv sync` does."""
    found = list(_packages(root))
    going = {name for key in remove for name in LIBRARIES[key].packages}
    commands = []
    for group in dict.fromkeys(group for _, group in found):
        names = [name for name, where in found if where == group and name in going]
        if names:
            commands.append(
                ["uv", "remove", "--frozen", *(["--group", group] if group else []), *names]
            )
    have = {name for name, _ in found}
    for dev in (False, True):
        packages = [
            f"{name}>={version}"
            for key, library in LIBRARIES.items()
            if key in add and library.dev is dev
            for name, (version, _) in library.packages.items()
            if name not in have
        ]
        if packages:
            commands.append(["uv", "add", "--frozen", *(["--dev"] if dev else []), *packages])
    return commands


def importers(root: Path, keys: Iterable[str]) -> list[Path]:
    """The .py files that import one of these libraries, and the forms with a Chart."""
    keys = set(keys)
    modules = [_MODULES.get(name, name) for key in keys for name in LIBRARIES[key].packages]
    if not modules:
        return []
    name = rf"(?:{'|'.join(modules)})\b"
    found = re.compile(
        rf"^[ \t]*(?:from[ \t]+{name}|import[ \t](?:.*[ ,])?{name})".encode(), re.MULTILINE
    )
    users = [path for path in _python_files(list_tree(root)) if found.search(path.read_bytes())]
    if "charts" in keys:
        forms = sorted((root / "src").rglob("*.pydeiform"))
        users += [path for path in forms if b'"type": "Chart"' in path.read_bytes()]
    return users


def plan_main_form(project: Project, form: Path, text: str) -> FileEdits | None:
    """The names to change in `text`, the src/main.py, so that the app starts with `form`; None
    when it does not start the one of now in a way we know."""
    path = project.root / "src" / "main.py"
    old = project.main_form
    edits = form_name_edits(project, path, old, form, text) if form.parent == old.parent else []
    return FileEdits(path, text, edits) if edits else None
