"""Project files for the Studio explorer: listing, hiding, creating, renaming, deleting."""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from send2trash import send2trash

from .project import Project

ALWAYS_HIDDEN = frozenset({".venv", "__pycache__", ".git", ".pytest_cache", ".ruff_cache"})


def _translate(pattern: str) -> str:
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return "".join(out)


class IgnoreRules:
    """The subset of the .gitignore format described in the task 5 spec."""

    def __init__(self, lines: list[str]) -> None:
        self._rules: list[tuple[re.Pattern[str], bool, bool]] = []
        for raw in lines:
            pattern = raw.strip()
            if not pattern or pattern.startswith("#"):
                continue
            negate = pattern.startswith("!")
            pattern = pattern.removeprefix("!")
            dir_only = pattern.endswith("/")
            pattern = pattern.rstrip("/")
            anchored = "/" in pattern
            regex = _translate(pattern.lstrip("/"))
            if not anchored:
                regex = "(?:.*/)?" + regex
            self._rules.append((re.compile(regex), negate, dir_only))

    def ignored(self, rel: str, is_dir: bool) -> bool:
        result = False
        for regex, negate, dir_only in self._rules:
            if dir_only and not is_dir:
                continue
            if regex.fullmatch(rel):
                result = not negate
        return result


def load_ignore(root: Path) -> IgnoreRules:
    path = root / ".gitignore"
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:  # missing or unreadable: nothing is ignored
        return IgnoreRules([])
    return IgnoreRules(text.splitlines())


@dataclass(frozen=True)
class Entry:
    path: Path
    is_dir: bool
    generated: bool = False
    children: tuple["Entry", ...] = ()


def _is_generated(path: Path) -> bool:
    name = path.name
    return (
        name.endswith("_ui.py") and path.with_name(name[: -len("_ui.py")] + ".pydeiform").is_file()
    )


def _list(folder: Path, prefix: str, rules: IgnoreRules) -> list[Entry]:
    try:
        with os.scandir(folder) as it:
            items = list(it)
    except OSError:  # unreadable folder: shown empty
        return []
    entries = []
    for item in items:
        is_dir = item.is_dir()
        rel = prefix + item.name
        if item.name in ALWAYS_HIDDEN or rules.ignored(rel, is_dir):
            continue
        path = Path(item.path)
        if not is_dir:
            entries.append(Entry(path, False, _is_generated(path)))
        elif item.is_symlink() or item.is_junction():  # never follow links: they can loop
            entries.append(Entry(path, True))
        else:
            entries.append(Entry(path, True, children=tuple(_list(path, rel + "/", rules))))
    entries.sort(key=lambda e: (not e.is_dir, e.path.name.casefold()))
    return entries


def list_tree(root: Path) -> list[Entry]:
    """The project's files and folders, without the hidden ones; folders first."""
    return _list(root, "", load_ignore(root))


def form_files(path: Path) -> list[Path]:
    """The existing files of the form `path` belongs to, or [] when it is not a form file."""
    name = path.name
    for suffix in ("_ui.py", ".pydeiform", ".py"):
        if name.endswith(suffix):
            base = name[: -len(suffix)]
            break
    else:
        return []
    if not path.with_name(base + ".pydeiform").is_file():
        return []
    trio = [path.with_name(base + s) for s in (".pydeiform", ".py", "_ui.py")]
    return [p for p in trio if p.exists()]


def is_protected(project: Project, path: Path) -> bool:
    """Files the project needs to run, and the folders that hold them."""
    root = project.root
    needed = [root / "pyproject.toml", root / "src" / "main.py", *form_files(project.main_form)]
    return any(item == path or item.is_relative_to(path) for item in needed)


class FileOpError(Exception):
    pass


class PartialDelete(FileOpError):
    """Some files of a form are in the Recycle Bin, but not all of them."""

    def __init__(self, message: str, deleted: list[Path]) -> None:
        super().__init__(message)
        self.deleted = deleted


_INVALID_CHARS = set('<>:"|?*')
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"{p}{n}" for p in ("COM", "LPT") for n in range(1, 10))}


def check_name(folder: Path, name: str, current: Path | None = None) -> None:
    """Raise FileOpError unless `name` is a valid, free name in `folder`.

    `current` is the item being renamed: it may keep its name with other letter case.
    """
    if not name.strip():
        raise FileOpError("Enter a name")
    if "/" in name or "\\" in name:
        raise FileOpError("Names cannot contain / or \\")
    if _INVALID_CHARS & set(name) or any(ord(c) < 32 for c in name):
        raise FileOpError('Names cannot contain < > : " | ? *')
    if name[-1] in " .":
        raise FileOpError("Names cannot end with a space or a dot")
    if name.split(".")[0].upper() in _RESERVED:
        raise FileOpError(f"{name} is a reserved name on Windows")
    if name.casefold().endswith(".pydeiform"):
        raise FileOpError("Use File → New Form to create forms")
    _check_free(folder, name, current)


def _check_free(folder: Path, name: str, current: Path | None = None) -> None:
    key = name.casefold()
    for item in folder.iterdir():
        if item.name.casefold() == key and item != current:
            raise FileOpError(f"{name} already exists")


def create_file(folder: Path, name: str) -> Path:
    check_name(folder, name)
    path = folder / name
    with open(path, "xb"):
        pass
    return path


def create_folder(folder: Path, name: str) -> Path:
    check_name(folder, name)
    path = folder / name
    path.mkdir()
    return path


def _check_change(project: Project, path: Path) -> None:
    if not path.exists():
        raise FileOpError(f"{path.name} no longer exists")
    if is_protected(project, path):
        raise FileOpError(
            f"{path.name} is needed to run the project and cannot be moved, renamed or deleted"
        )


def rename(project: Project, path: Path, new_name: str) -> Path:
    _check_change(project, path)
    if form_files(path):
        raise FileOpError("This file is renamed with its form")
    check_name(path.parent, new_name, current=path)
    return path.rename(path.with_name(new_name))


def move(project: Project, path: Path, folder: Path) -> list[tuple[Path, Path]]:
    """Move `path` (or its whole form) into `folder`; returns the old and new path of each.
    When a file of a form cannot go, the ones that went come back."""
    _check_change(project, path)
    if not folder.is_dir():
        raise FileOpError(f"{folder.name} is not a folder")
    if not folder.resolve().is_relative_to(project.root.resolve()):  # a link can lead outside
        raise FileOpError("Files can only be moved inside the project")
    if folder.is_relative_to(path):
        raise FileOpError(f"{path.name} cannot be moved into itself")
    if folder == path.parent:
        raise FileOpError(f"{path.name} is already in this folder")
    moves = [(old, folder / old.name) for old in form_files(path) or [path]]
    for _, new in moves:
        _check_free(folder, new.name)
    done = []
    try:
        for old, new in moves:
            old.rename(new)
            done.append((old, new))
    except OSError:
        for old, new in reversed(done):
            new.rename(old)
        raise
    return moves


def delete_targets(project: Project, path: Path) -> list[Path]:
    """What deleting `path` removes: the whole form for a form file, else `path` itself."""
    _check_change(project, path)
    return form_files(path) or [path]


def count_files(folder: Path) -> int:
    """Files inside `folder`, without following links (as the listing does)."""
    total = 0
    try:
        with os.scandir(folder) as it:
            items = list(it)
    except OSError:
        return 0
    for item in items:
        if item.is_symlink() or item.is_junction():
            continue
        if item.is_dir():
            total += count_files(Path(item.path))
        else:
            total += 1
    return total


def delete(project: Project, path: Path, trash: Callable[[str], None] = send2trash) -> list[Path]:
    """Move `path` (or its whole form) to the Recycle Bin; returns what was removed.
    Raises PartialDelete when only the first files of a form went."""
    targets = delete_targets(project, path)
    for i, target in enumerate(targets):
        try:
            trash(str(target))
        except OSError as exc:
            if i == 0:
                raise
            left = ", ".join(t.name for t in targets[i:])
            raise PartialDelete(f"Could not delete {left}: {exc}", targets[:i]) from exc
    return targets
