"""The Database menu (spec 2026-12-27-database-menu): models, and migrations made by the
project's own Alembic."""

import asyncio
import os
import re
import subprocess
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path

import flet as ft

from pydei.designer import (
    FileOpError,
    ProjectError,
    create_model,
    has_database,
    migrations_dir,
    venv_python,
)

from .bottom_panel import CONSOLE
from .dialogs import ask, ask_text, show_message
from .strings import TEXT
from .title_bar import menu
from .window import Studio

_CHANGED = "New upgrade operations detected"  # what `alembic check` says of a changed model
_HEAD = re.compile(r"^Rev: (\w+).*?^Path: ([^\r\n]+)", re.MULTILINE | re.DOTALL)


def run_alembic(
    root: Path,
    python: Path | str,
    args: Sequence[str],
    on_start: Callable[[subprocess.Popen], None],
) -> tuple[int, str]:
    """The exit code and all the output (blocking)."""
    try:
        process = subprocess.Popen(
            [str(python), "-m", "alembic", *args],
            cwd=root,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        return 1, str(exc)
    on_start(process)
    text = process.communicate()[0]
    return process.returncode, text


class DatabaseMenu:
    """`begin` saves the files and gets the project's environment ready, and answers whether the
    database can be used now; `end` always comes after a True."""

    def __init__(
        self,
        page: ft.Page,
        studio: Studio,
        begin: Callable[[], Awaitable[bool]],
        end: Callable[[], None],
        on_open_file: Callable[[Path, bool], Awaitable[None]],
        on_deleted: Callable[[list[Path]], Awaitable[None]],
    ) -> None:
        self.page = page
        self.studio = studio
        self.begin = begin
        self.end = end
        self.on_open_file = on_open_file
        self.on_deleted = on_deleted
        self.root = studio.state.project.root
        items = [
            ("new_model", self.new_model),
            ("create_migration", self.create_migration),
            ("update_database", self.update),
            ("undo_migration", self.undo_migration),
            ("migration_history", self.history),
        ]
        self.control = menu(TEXT["menu_database"], [(TEXT[k], self._item(f)) for k, f in items])
        self.refresh(enabled=False)

    @staticmethod
    def _item(action: Callable[[], Awaitable[None]]) -> Callable:
        async def on_click(e: ft.Event) -> None:
            await action()

        return on_click

    def refresh(self, enabled: bool) -> None:
        """`enabled`: the project's code can run, and the app is not using the database."""
        self.control.visible = has_database(self.root)
        for item in self.control.controls[1:]:  # a new model runs nothing
            item.disabled = not enabled

    async def _ask(self, title: str, label: str) -> str | None:
        state = self.studio.state
        state.typing = True  # Delete in the dialog edits text, not the form
        try:
            return await ask_text(self.page, TEXT[title], TEXT[label])
        finally:
            state.typing = False

    async def _run(self, *args: str) -> tuple[int, str]:
        def keep(process: subprocess.Popen) -> None:
            self.studio.sync_process = process  # closing the Studio ends it

        return await asyncio.to_thread(run_alembic, self.root, venv_python(self.root), args, keep)

    def _show(self, kind: str, text: str) -> None:
        for line in text.splitlines():
            self.studio.bottom.write(kind, line)
        self.studio.bottom.show_tab(CONSOLE)

    def _done(self, text: str) -> None:
        self.studio.bottom.write("ok", text)
        show_message(self.page, text)

    def _failed(self, text: str) -> None:
        self._show("err", text)
        show_message(self.page, TEXT["database_failed"])

    async def _output(self, *args: str) -> str | None:
        """What the command wrote; None, with the error on the screen, if it failed."""
        code, text = await self._run(*args)
        if code == 0:
            return text
        self._failed(text)
        return None

    # The items

    async def new_model(self) -> None:
        name = await self._ask("new_model_title", "new_model_prompt")
        if not name:
            return
        try:
            path = create_model(self.root, name)
        except (ProjectError, FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        await self.on_open_file(path, True)

    async def create_migration(self) -> None:
        text = await self._ask("create_migration_title", "create_migration_prompt")
        if not text or not await self.begin():
            return
        try:
            path = await self._new_migration(text)
        finally:
            self.end()
        if path is not None:
            await self.on_open_file(path, True)
            self._done(TEXT["migration_created"])

    async def _new_migration(self, text: str) -> Path | None:
        # Alembic compares the models with the database, which must have the other migrations
        if await self._output("upgrade", "head") is None:
            return None
        code, found = await self._run("check")
        if code == 0:
            show_message(self.page, TEXT["no_model_changes"])
            return None
        if _CHANGED not in found:
            self._failed(found)
            return None
        folder = migrations_dir(self.root)
        before = set(folder.glob("*.py"))
        if await self._output("revision", "--autogenerate", f"--message={text}") is None:
            return None
        return next(iter(set(folder.glob("*.py")) - before), None)

    async def update(self) -> None:
        if not await self.begin():
            return
        try:
            if await self._output("upgrade", "head") is not None:
                self._done(TEXT["database_updated"])
        finally:
            self.end()

    async def undo_migration(self) -> None:
        if not await self.begin():
            return
        try:
            deleted = await self._undo()
        finally:
            self.end()
        if deleted:
            await self.on_deleted(deleted)

    async def _undo(self) -> list[Path]:
        heads = await self._output("heads", "--verbose")
        if heads is None:
            return []
        found = _HEAD.findall(heads)
        if len(found) != 1:
            text = "several_migrations" if found else "no_migrations"
            show_message(self.page, TEXT[text])
            return []
        [(revision, name)] = found
        path = Path(name)
        current = await self._output("current")
        if current is None:
            return []
        applied = revision in current.split()
        message = TEXT["undo_applied" if applied else "undo_not_applied"].format(file=path.name)
        title, yes = TEXT["undo_migration_title"], TEXT["undo_yes"]
        if not await ask(self.page, title, message, yes, TEXT["cancel"]):
            return []
        if applied and await self._output("downgrade", "-1") is None:
            return []
        try:
            return self.studio.state.delete_path(path)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return []

    async def history(self) -> None:
        if not await self.begin():
            return
        try:
            text = await self._output("history", "--indicate-current")
        finally:
            self.end()
        if text:
            self._show("info", text)
        elif text is not None:
            show_message(self.page, TEXT["no_migrations"])
