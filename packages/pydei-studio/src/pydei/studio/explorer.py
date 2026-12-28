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
    form_files,
    list_tree,
)

from .clicks import DoubleClick
from .design_area import feedback
from .dialogs import ask, ask_text, show_message
from .strings import TEXT
from .window import Studio

_SELECTED = ft.Colors.SECONDARY_CONTAINER
_ROW = 26  # height of a line
_INDENT = 14
_GROUP = "files"  # what is dragged here

_ICONS = {
    ft.Icons.CODE: (".py", ".pyw", ".pyi"),
    ft.Icons.DASHBOARD_OUTLINED: (".pydeiform",),
    ft.Icons.IMAGE_OUTLINED: (".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp"),
    ft.Icons.SETTINGS_OUTLINED: (".toml", ".json", ".yaml", ".yml", ".ini", ".cfg", ".gitignore"),
    ft.Icons.ARTICLE_OUTLINED: (".md", ".txt", ".rst"),
}


def file_icon(name: str) -> ft.Icons:
    name = name.lower()
    return next(
        (icon for icon, ends in _ICONS.items() if name.endswith(ends)),
        ft.Icons.INSERT_DRIVE_FILE_OUTLINED,
    )


def _form_of(path: Path) -> Path:
    """The form a generated `x_ui.py` comes from."""
    return path.with_name(path.name.removesuffix("_ui.py") + ".pydeiform")


def _header_button(icon: ft.Icons, tooltip: str, on_click) -> ft.IconButton:
    return ft.IconButton(
        icon, icon_size=16, width=26, height=26, padding=0, tooltip=tooltip, on_click=on_click
    )


class Explorer:
    """Clicking a folder opens or closes it; clicking a file opens it and leaves the keyboard
    here, and a second quick click takes it to the text.
    A form's generated file is shown under the form, closed until its arrow is clicked."""

    def __init__(
        self,
        studio: Studio,
        page: ft.Page,
        on_open_file: Callable[[Path, bool], Awaitable[None]],  # the file, and whether to edit it
        on_renamed: Callable[[Path, Path], Awaitable[None]],
        on_deleted: Callable[[list[Path]], Awaitable[None]],
    ) -> None:
        self.studio = studio
        self.page = page
        self.on_open_file = on_open_file
        self.on_renamed = on_renamed
        self.on_deleted = on_deleted
        self.on_refreshed: Callable[[], None] = lambda: None
        self.root = studio.state.project.root
        self.expanded: set[Path] = {self.root / "src", self.root / "src" / "forms"}
        self.selected: Path | None = None
        self.active: Path | None = None  # the file of the active tab
        self.changed: set[Path] = set()  # files with unsaved changes
        self.shown: list[Path] = []  # one per line, in order
        self.focused = False  # the keyboard is here
        self._clicks = DoubleClick()
        # as in the Component Tree: what has the focus while the keys are for the lines
        self._keys = ft.TextField(
            read_only=True,
            show_cursor=False,
            width=1,
            height=1,
            opacity=0,
            border=ft.NoInputBorder(),
            on_focus=lambda e: self._focus(True),
            on_blur=lambda e: self._focus(False),
        )
        self._tree: list[Entry] = []  # what is shown
        self.scripts: list[Path] = []  # the files that can be run, src/main.py first
        self._top, self._height = 0.0, 0.0  # what the list shows, in pixels
        self._rows = ft.ListView(
            spacing=0,
            item_extent=_ROW,
            on_scroll=self._on_scroll,
            on_size_change=self._on_size,
        )
        header = ft.Row(
            [
                self._keys,
                ft.Text(
                    TEXT["explorer"].upper(),
                    size=11,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    expand=True,
                ),
                _header_button(
                    ft.Icons.NOTE_ADD_OUTLINED,
                    TEXT["new_file"],
                    lambda e: self.new_item(folder=False),
                ),
                _header_button(
                    ft.Icons.CREATE_NEW_FOLDER_OUTLINED,
                    TEXT["new_folder"],
                    lambda e: self.new_item(folder=True),
                ),
                _header_button(ft.Icons.REFRESH, TEXT["refresh"], lambda e: self.refresh()),
            ],
            spacing=0,
        )
        content = ft.Column(
            [
                ft.Container(header, padding=ft.Padding.only(left=7)),
                # The empty space below the lines is the project's folder. A DragTarget ignores
                # `expand`, so the Container has it.
                ft.Container(self._drop_target(self._rows, self.root), expand=True),
            ],
            expand=True,
            spacing=2,
        )
        self.control = ft.Container(content, expand=True, border_radius=4)
        self._focus(False)
        studio.state.listeners.append(self.sync)  # the form has changes, or was saved
        self.refresh()

    # Keyboard

    def _focus(self, focused: bool) -> None:
        self.focused = focused
        color = ft.Colors.PRIMARY if focused else ft.Colors.TRANSPARENT
        self.control.border = ft.Border.all(1, color)
        try:
            self.control.update()
        except RuntimeError:  # not on the page yet
            pass

    async def focus(self) -> None:
        try:
            await self._keys.focus()
        except RuntimeError:  # not on the page yet
            pass

    async def press(self, key: str) -> bool:
        """A key pressed in the window. False: it is not for the Explorer."""
        if not self.focused or key != "F2" or self.selected not in self.shown:
            return False
        await self.rename(self.selected)
        await self.focus()  # the dialog took it
        return True

    async def click(self, path: Path) -> None:
        """Click on a line."""
        again = self._clicks.again(path)
        self.selected = path
        if path.is_dir():
            self.toggle(path)
        else:
            self.refresh()
            await self.on_open_file(path, again)
            if again:
                return
        await self.focus()

    # Tree

    def refresh(self) -> None:
        tree = self._tree = list_tree(self.root)
        self.shown = []
        self._rows.controls = self._lines(tree, 0)
        self.scripts = self._scripts(tree)
        try:
            self._rows.update()
        except RuntimeError:  # not on the page yet
            pass
        self.on_refreshed()

    def check_disk(self) -> None:
        """Show what other programs did to the files."""
        if list_tree(self.root) != self._tree:
            self.refresh()

    def _scripts(self, tree: list[Entry]) -> list[Path]:
        """The .py files worth running: not generated, not a package's __init__, and not a
        form's code, which only defines its class."""
        main, found = self.root / "src" / "main.py", []
        pending = list(tree)
        while pending:
            entry = pending.pop(0)
            pending.extend(entry.children)
            path = entry.path
            if entry.is_dir or path.suffix != ".py" or path.name == "__init__.py":
                continue
            if not form_files(path):
                found.append(path)
        return sorted(found, key=lambda p: (p != main, p))

    def _lines(self, entries: list[Entry], level: int) -> list[ft.Control]:
        generated = {_form_of(e.path): e for e in entries if e.generated}
        lines: list[ft.Control] = []
        for entry in entries:
            if entry.generated:  # shown under its form
                continue
            own = generated.get(entry.path)
            opened = entry.path in self.expanded
            lines.append(self._row(entry, level, opened if entry.is_dir or own else None))
            if opened and own is not None:
                lines.append(self._row(own, level + 1, None))
            elif opened:
                lines.extend(self._lines(list(entry.children), level + 1))
        return lines

    def toggle(self, path: Path) -> None:
        """Open or close a folder, or a form's generated file."""
        self.expanded.symmetric_difference_update({path})
        self.refresh()

    def _menu_items(self, entry: Entry) -> list[ft.PopupMenuItem]:
        path = entry.path

        def item(text: str, action) -> ft.PopupMenuItem:
            return ft.PopupMenuItem(content=TEXT[text], height=32, on_click=action)

        items = [
            item("rename", lambda e: self.rename(path)),
            item("delete", lambda e: self.delete(path)),
        ]
        if entry.is_dir:
            items[:0] = [
                item("new_file", lambda e: self.new_item(False, path)),
                item("new_folder", lambda e: self.new_item(True, path)),
            ]
        return items

    def _row(self, entry: Entry, level: int, opened: bool | None) -> ft.Control:
        """One line; `opened` is None when there is nothing to open."""
        path = entry.path
        self.shown.append(path)
        muted = ft.Colors.ON_SURFACE_VARIANT
        if entry.is_dir:
            icon = ft.Icons.FOLDER_OPEN_OUTLINED if opened else ft.Icons.FOLDER_OUTLINED
            color = muted
        else:
            icon = file_icon(path.name)
            code, form = path.suffix == ".py", path.suffix == ".pydeiform"
            color = ft.Colors.SECONDARY if code else ft.Colors.PRIMARY if form else muted
        if entry.generated:
            color = muted
        guide = ft.Border.only(left=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT))
        arrow = ft.Icons.EXPAND_MORE if opened else ft.Icons.CHEVRON_RIGHT
        more = ft.PopupMenuButton(
            content=ft.Icon(ft.Icons.MORE_HORIZ, size=16, color=muted),
            padding=0,
            tooltip=TEXT["more"],
            items=self._menu_items(entry),
            opacity=0,  # shown on hover; still reachable with the keyboard
        )

        def on_hover(e: ft.Event) -> None:
            more.opacity = 1 if e.data else 0
            more.update()

        async def on_click(e: ft.Event) -> None:
            await self.click(path)

        parts: list[ft.Control] = [
            *(ft.Container(width=_INDENT, height=_ROW, border=guide) for _ in range(level)),
            ft.Container(
                ft.Icon(arrow, size=16, color=muted) if opened is not None else None,
                width=16,
                on_click=(lambda e: self.toggle(path)) if opened is not None else None,
            ),
            ft.Icon(icon, size=16, color=color),
            ft.Container(width=4),
            ft.Text(
                path.name,
                size=13,
                color=muted if entry.generated else None,
                no_wrap=True,
                overflow=ft.TextOverflow.ELLIPSIS,
                expand=True,
                tooltip=TEXT["generated"] if entry.generated else None,
            ),
        ]
        if path in self.changed:
            parts.append(ft.Text("●", size=10, tooltip=TEXT["unsaved"]))
        parts.append(more)
        line = ft.Container(
            content=ft.Row(parts, spacing=0),
            height=_ROW,
            padding=ft.Padding.only(left=4, right=6),
            border_radius=4,
            bgcolor=_SELECTED if path == self.selected else None,
            on_click=on_click,
            on_hover=on_hover,
        )
        moving = ft.Draggable(
            group=_GROUP,
            data=path,
            content=line,
            content_feedback=feedback(path.name),
        )
        target = self._drop_target(moving, path if entry.is_dir else path.parent, mark=line)
        return ft.ContextMenu(content=target, secondary_items=self._menu_items(entry))

    # Moving by dragging

    def can_drop(self, path: Path, folder: Path) -> bool:
        return folder != path.parent and not folder.is_relative_to(path)

    def _drop_target(
        self, content: ft.Control, folder: Path, mark: ft.Container | None = None
    ) -> ft.DragTarget:
        """Dropping a line on `content` moves its file to `folder`; `mark` shows it."""

        def paint(over: bool) -> None:
            if mark is not None:
                mark.border = ft.Border.all(1, ft.Colors.PRIMARY) if over else None
                mark.update()

        async def drop(e: ft.DragTargetEvent) -> None:
            paint(False)
            if self.can_drop(e.src.data, folder):
                await self.move(e.src.data, folder)

        return ft.DragTarget(
            content,
            group=_GROUP,
            on_will_accept=lambda e: paint(e.accept and self.can_drop(e.src.data, folder)),
            on_leave=lambda e: paint(False),
            on_accept=drop,
        )

    # Following the editor

    def sync(self) -> None:
        """Select the active tab's file and mark the files with unsaved changes."""
        tabs, state = self.studio.editor.tabs, self.studio.state
        changed = {t.path for t in tabs.dirty_tabs()}
        if state.dirty and state.form_path is not None:
            changed.add(state.form_path)
        active = tabs.active.path if tabs.active is not None else None
        moved = active != self.active
        if not moved and changed == self.changed:
            return
        self.active, self.changed = active, changed
        follow = moved and active is not None and active.is_relative_to(self.root)
        if follow:
            self.selected = active
            self.expanded.update(p for p in active.parents if p != self.root)
            if active.name.endswith("_ui.py"):
                self.expanded.add(_form_of(active))
        self.refresh()
        if follow:
            self.page.run_task(self._show_selected)

    def _on_scroll(self, e: ft.OnScrollEvent) -> None:
        self._top, self._height = e.pixels, e.viewport_dimension

    def _on_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self._height = e.height

    async def _show_selected(self) -> None:
        """Scroll to the selected line when it is out of sight."""
        if self.selected not in self.shown:
            return
        at = self.shown.index(self.selected) * _ROW
        if at < self._top or at + _ROW > self._top + self._height:
            await self._rows.scroll_to(offset=max(0, at - self._height / 2))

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
        if not folder:
            await self.on_open_file(path, True)

    def form_renamed(self, old: Path, new: Path) -> None:
        self.expanded = {new if p == old else p for p in self.expanded}
        self.selected = new
        self.refresh()

    async def rename(self, path: Path) -> None:
        if form := form_files(path):
            old = form[0].stem
            name = await self._ask_name(TEXT["rename_form_title"], value=old, ok=TEXT["rename"])
            if name and name != old:
                await self.studio.sync.rename_form(self.page, form[0], name)
            return
        name = await self._ask_name(TEXT["rename"], value=path.name, ok=TEXT["rename"])
        if not name or name == path.name:
            return
        try:
            new = self.studio.state.rename_path(path, name)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        await self._moved(path, [(path, new)])

    async def _moved(self, path: Path, moves: list[tuple[Path, Path]]) -> None:
        """`path` is the line the user acted on; `moves` has every file or folder that went."""
        for old, new in moves:
            self.expanded = {
                new / p.relative_to(old) if p.is_relative_to(old) else p for p in self.expanded
            }
        self.selected = dict(moves)[path]
        self.expanded.update(p for p in self.selected.parents if p.is_relative_to(self.root))
        self.refresh()
        for old, new in moves:
            await self.on_renamed(old, new)

    async def move(self, path: Path, folder: Path) -> None:
        files = form_files(path) or [path]
        where = folder.name if folder == self.root else folder.relative_to(self.root).as_posix()
        names = ", ".join(p.name for p in files)
        message = TEXT["move_prompt"].format(files=names, folder=where)
        if path.is_dir() or any(p.suffix == ".py" for p in files):
            message += "\n\n" + TEXT["move_imports"]
        if not await ask(self.page, TEXT["move"], message, TEXT["move"], TEXT["cancel"]):
            return
        try:
            moves = self.studio.state.move_path(path, folder)
        except (FileOpError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        await self._moved(path, moves)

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
            deleted = getattr(exc, "deleted", [])  # some files of a form can be gone
        self.refresh()
        if deleted:
            await self.on_deleted(deleted)
