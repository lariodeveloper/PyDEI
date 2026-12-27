"""Opening and creating projects: the start screen, the File menu and the terminal
(spec 2026-12-26-start-screen)."""

import asyncio
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

import flet as ft

from pydei.designer import (
    Project,
    ProjectError,
    SourceResult,
    create_project,
    ensure_runtime_source,
    load_project,
    project_name_from_folder,
)

from .dialogs import choose, show_error, show_message
from .environment import find_runtime_dir, git_init
from .preferences import Preferences
from .strings import TEXT
from .theme import CODE_FONT

RECENT_LIMIT = 10


def recent(prefs: Preferences) -> list[Path]:
    """The last projects opened, newest first. One may be gone: looking could wait on a network."""
    return [Path(line) for line in (prefs.get("recent") or "").splitlines()]


def _set_recent(prefs: Preferences, roots: list[Path]) -> None:
    prefs.set("recent", "\n".join(str(root) for root in roots[:RECENT_LIMIT]))


def remember(prefs: Preferences, root: Path) -> None:
    _set_recent(prefs, [root, *(p for p in recent(prefs) if p != root)])


def forget(prefs: Preferences, root: Path) -> None:
    _set_recent(prefs, [p for p in recent(prefs) if p != root])


async def pick_folder(title: str) -> Path | None:
    folder = await ft.FilePicker().get_directory_path(dialog_title=title)
    return Path(folder) if folder else None


async def find(page: ft.Page, path: Path) -> Project | None:
    """The project in `path`; None after showing why it does not open."""
    try:
        project = load_project(path)
        message = TEXT["not_a_project"].format(path=path)
    except (ProjectError, OSError) as exc:
        project, message = None, str(exc)
    if project is None:
        await show_error(page, TEXT["existing_project"], message)
    return project


def set_trust(studio, root: Path, trusted: bool) -> None:
    """Remember whether the code of the project may run (RF-003): in the preferences, so that a
    project can't say it by itself."""
    studio.trusted = trusted
    studio.prefs.set(f"trust:{root}", "yes" if trusted else "no")


async def ask_trust(page: ft.Page, studio, project: Project) -> bool:
    """Set `studio.trusted`, asking the first time a folder is opened. False: do not open it."""
    saved = studio.prefs.get(f"trust:{project.root}")
    if saved in ("yes", "no"):
        studio.trusted = saved == "yes"
        return True
    message = ft.Column(
        [ft.Text(str(project.root), font_family=CODE_FONT), ft.Text(TEXT["trust_text"])],
        width=500,
        tight=True,
    )
    options = [TEXT["cancel"], TEXT["open_restricted"], TEXT["trust_open"]]
    answer = await choose(page, TEXT["trust_title"], message, options)
    if not answer:
        return False
    set_trust(studio, project.root, answer == 2)
    return True


async def create(
    page: ft.Page, studio, path: Path, git: bool, libraries: Iterable[str] | None = None
) -> Project | None:
    """A new project in `path`; None after showing why it was not created."""
    runtime_dir = find_runtime_dir()
    if runtime_dir is None:
        await show_error(page, TEXT["env_error_title"], TEXT["runtime_not_found"])
        return None
    try:
        name = project_name_from_folder(path)
        project = create_project(
            path, name, runtime_dir, gitignore=git, libraries=libraries, app_name=path.name
        )
    except (ProjectError, OSError) as exc:
        await show_error(page, TEXT["new_project"], str(exc))
        return None
    set_trust(studio, project.root, True)
    if git:
        error = await asyncio.to_thread(git_init, project.root)
        if error is not None:
            await show_error(page, TEXT["use_git"], TEXT["git_failed"].format(error=error))
    return project


async def prepare(page: ft.Page, project: Project) -> bool:
    """Point the project at this Studio's runtime; False when its environment can't be used."""
    runtime_dir = find_runtime_dir()
    if runtime_dir is None:
        await show_error(page, TEXT["env_error_title"], TEXT["runtime_not_found"])
        return False
    try:
        if ensure_runtime_source(project.root, runtime_dir) is SourceResult.FIXED:
            show_message(page, TEXT["source_fixed"])
    except (ProjectError, OSError) as exc:
        await show_error(page, TEXT["env_error_title"], str(exc))
        return False
    return True


def open_in_new_studio(*args: str) -> None:
    """Another project gets its own Studio, and this one stays open."""
    # -P: no import from the current folder, where our modules have common names
    subprocess.Popen([sys.executable, "-P", "-m", "pydei.studio", *args])
