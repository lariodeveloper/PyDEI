"""Project explorer (spec 2026-12-09-project-explorer): the project's files as a tree."""

from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.designer import (
    Entry,
    FileOpError,
    count_files,
    create_file,
    create_folder,
    delete_targets,
    list_tree,
)

from .dialogs import ask, ask_text, show_message
from .strings import TEXT
from .window import Studio

_SELECTED = ft.Colors.SECONDARY_CONTAINER


class Explorer:
    """Clicking a folder opens or closes it; clicking a file opens it (Enter does the same)."""

    def __init__(
        self,
        studio: Studio,
        page: ft.Page,
        on_open_file: Callable[[Path], Awaitable[None]],
        on_renamed: Callable[[Path, Path], Awaitable[None]],
        on_deleted: Callable[[list[Path]], Awaitable[None]],
    ) -> None:
        self.studio = studio
        self.page = page
        self.on_open_file = on_open_file
        self.on_renamed = on_renamed
        self.on_deleted = on_deleted
        self.root = studio.state.project.root
        self.expanded: set[Path] = {self.root / "src", self.root / "src" / "forms"}
        self.selected: Path | None = None
        self._rows = ft.ListView(expand=True, spacing=0)
        header = ft.Row(
            [
                ft.Text(studio.state.project.name, weight=ft.FontWeight.BOLD, expand=True),
                ft.IconButton(
                    ft.Icons.NOTE_ADD_OUTLINED,
                    tooltip=TEXT["new_file"],
                    on_click=lambda e: self.new_item(folder=False),
                ),
                ft.IconButton(
                    ft.Icons.CREATE_NEW_FOLDER_OUTLINED,
                    tooltip=TEXT["new_folder"],
                    on_click=lambda e: self.new_item(folder=True),
                ),
                ft.IconButton(
                    ft.Icons.REFRESH, tooltip=TEXT["refresh"], on_click=lambda e: self.refresh()
                ),
            ],
            spacing=0,
        )
        self.control = ft.Column(
            [ft.Text(TEXT["explorer"].upper(), size=12), header, self._rows],
            expand=True,
            spacing=0,
        )
        self.refresh()

    # Tree

    def refresh(self) -> None:
        self._rows.controls = self._lines(list_tree(self.root), 0)
        try:
            self._rows.update()
        except RuntimeError:  # not on the page yet
            pass

    def _lines(self, entries: list[Entry], level: int) -> list[ft.Control]:
        lines: list[ft.Control] = []
        for entry in entries:
            lines.append(self._row(entry, level))
            if entry.is_dir and entry.path in self.expanded:
                lines.extend(self._lines(list(entry.children), level + 1))
        return lines

    def _row(self, entry: Entry, level: int) -> ft.Control:
        path = entry.path
        if entry.is_dir:
            opened = path in self.expanded
            icon = ft.Icons.FOLDER_OPEN if opened else ft.Icons.FOLDER
        else:
            icon = ft.Icons.INSERT_DRIVE_FILE_OUTLINED
        muted = ft.Colors.ON_SURFACE_VARIANT if entry.generated else None
        label: list[ft.Control] = [
            ft.Icon(icon, size=16, color=muted),
            ft.Text(path.name, color=muted, no_wrap=True, expand=True),
        ]
        if entry.generated:
            label.insert(2, ft.Text(TEXT["generated"], size=11, italic=True, color=muted))
        items = [
            ft.PopupMenuItem(content=TEXT["rename"], on_click=lambda e: self.rename(path)),
            ft.PopupMenuItem(content=TEXT["delete"], on_click=lambda e: self.delete(path)),
        ]
        if entry.is_dir:
            items[:0] = [
                ft.PopupMenuItem(
                    content=TEXT["new_file"], on_click=lambda e: self.new_item(False, path)
                ),
                ft.PopupMenuItem(
                    content=TEXT["new_folder"], on_click=lambda e: self.new_item(True, path)
                ),
            ]
        label.append(
            ft.PopupMenuButton(icon=ft.Icons.MORE_HORIZ, tooltip=TEXT["more"], items=items)
        )

        async def on_click(e: ft.Event) -> None:
            self.selected = path
            if entry.is_dir:
                self.expanded.symmetric_difference_update({path})
                self.refresh()
            else:
                self.refresh()
                await self.on_open_file(path)

        return ft.Container(
            content=ft.Row(label, spacing=4),
            padding=ft.Padding.only(left=4 + 16 * level, right=4),
            bgcolor=_SELECTED if path == self.selected else None,
            on_click=on_click,
        )

    # Actions

    def _target_folder(self) -> Path:
        if self.selected is None or not self.selected.exists():
            return self.root
        return self.selected if self.selected.is_dir() else self.selected.parent

    async def _ask_name(self, title: str, value: str = "", ok: str = TEXT["create"]) -> str | None:
        state = self.studio.state
        state.typing = True  # Delete in the dialog edits text, not the form
        try:
            return await ask_text(self.page, title, TEXT["file_name"], value=value, ok=ok)
        finally:
            state.typing = False

    async def new_item(self, folder: bool, parent: Path | None = None) -> None:
        parent = parent or self._target_folder()
        title = TEXT["new_folder"] if folder else TEXT["new_file"]
        name = await self._ask_name(title)
        if not name:
            return
        try:
            path = (create_folder if folder else create_file)(parent, name)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        self.expanded.add(parent)
        self.selected = path
        self.refresh()

    async def rename(self, path: Path) -> None:
        name = await self._ask_name(TEXT["rename"], value=path.name, ok=TEXT["rename"])
        if not name or name == path.name:
            return
        try:
            new = self.studio.state.rename_path(path, name)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        self.expanded = {
            new / p.relative_to(path) if p.is_relative_to(path) else p for p in self.expanded
        }
        self.selected = new
        self.refresh()
        await self.on_renamed(path, new)

    async def delete(self, path: Path) -> None:
        state = self.studio.state
        try:
            targets = delete_targets(state.project, path)
        except FileOpError as exc:
            show_message(self.page, str(exc))
            return
        if path.is_dir():
            message = TEXT["delete_folder"].format(name=path.name, count=count_files(path))
        else:
            message = TEXT["delete_files"].format(files="\n".join(p.name for p in targets))
        if state.would_lose_changes(targets):
            message += "\n\n" + TEXT["unsaved_lost"]
        if tabs := self.studio.editor.dirty_within(targets):
            message += "\n\n" + TEXT["unsaved_tabs_lost"].format(files="\n".join(tabs))
        if not await ask(self.page, TEXT["delete_title"], message):
            return
        try:
            deleted = state.delete_path(path)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            self.refresh()
            return
        self.refresh()
        await self.on_deleted(deleted)
