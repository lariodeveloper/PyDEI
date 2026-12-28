"""Tabbed code editor of the main window (spec 2026-12-13-tabbed-editor).

One Monaco editor shows one document per tab; the tab rules live in `tabs.py` and the file
reading and writing in `pydei.designer.textfile`.
"""

import asyncio
import json
from collections import deque
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.designer import (
    Match,
    TextFileError,
    disk_signature,
    form_files,
    read_text_file,
    replace_matches,
    replacement,
    write_text_file,
)
from pydei.editor import CodeEditor, language_for

from .breakpoints import Breakpoints, body_line
from .clicks import DoubleClick
from .dialogs import choose, show_message
from .problems import Problems, summary, uri_path
from .strings import TEXT
from .tabs import Tab, TabSet
from .theme import is_dark

COMPLETION_TIMEOUT = 5  # seconds; the editor must never wait for an answer that never comes


def _generated(path: Path) -> bool:
    return path.name.endswith("_ui.py") and bool(form_files(path))


def _python(path: Path) -> bool:
    return language_for(path.name) == "python"


def _position(data: dict) -> dict:
    """The LSP parameters for a position the editor asks about."""
    position = {"line": data["line"], "character": data["character"]}
    return {"textDocument": {"uri": data["uri"]}, "position": position}


class EditorArea:
    def __init__(
        self, page: ft.Page, on_find_in_files: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.page = page
        self.on_find_in_files = on_find_in_files
        self.tabs = TabSet()
        self._clicks = DoubleClick()  # on the tabs
        self._checking = False  # a disk check is asking something: don't start another
        self.lsp = None  # the LanguageServer once the project's environment is ready
        self.root: Path | None = None  # the project's folder: files outside it are libraries
        # where each go to definition left from: (path, line, column), 1-based
        self._back: deque[tuple[Path, int, int]] = deque(maxlen=100)
        self.breakpoints: Breakpoints | None = None  # the project's, once it is open
        self.on_breakpoints: Callable[[], None] = lambda: None  # they changed: save them
        self.on_edited: Callable[[Path], None] = lambda path: None  # a file the app may run
        # the value of an expression in the paused app, for the mouse over the code
        self.on_evaluate: Callable[[str], Awaitable[str | None]] | None = None
        self.problems = Problems()
        self.on_tabs: Callable[[], None] = lambda: None  # the open, active or changed tabs changed
        self.on_text: Callable[[], None] = lambda: None  # some text was edited
        # what the main window does for a shortcut pressed in the editor, e.g. "f5"
        self.commands: dict[str, Callable[[], Awaitable[None]]] = {}
        self.on_problems: Callable[[], None] = lambda: None  # the problem list changed
        self.editor = CodeEditor(
            expand=True,
            dark=is_dark(page),
            shortcuts=[
                *("ctrl+s", "ctrl+w", "ctrl+shift+f", "ctrl+shift+h", "alt+left"),
                *("f5", "ctrl+f5", "shift+f5", "ctrl+shift+f5"),
                *("f4", "f6", "f9", "f10", "f11", "shift+f11"),
            ],
            on_change=self._on_change,
            on_edit=self._on_edit,
            on_shortcut=self._on_shortcut,
            on_complete=self._on_complete,
            on_resolve=self._on_resolve,
            on_definition=self._on_definition,
            on_goto=self._on_goto,
            on_hover=self._on_hover,
            on_breakpoint_click=self._on_breakpoint_click,
            on_breakpoints_moved=self._on_breakpoints_moved,
        )
        self._bar = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=0)
        bar = ft.Container(self._bar, bgcolor=ft.Colors.SURFACE)
        self._empty = ft.Text(TEXT["no_file"], color=ft.Colors.ON_SURFACE_VARIANT)
        self.control = ft.Column(
            [self._empty, bar, self.editor],
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self._redraw()

    # Drawing

    def _chip(self, tab: Tab) -> ft.Control:
        active = tab is self.tabs.active
        name = tab.path.name + (TEXT["deleted_suffix"] if tab.deleted else "")
        if tab.read_only:
            name += f" — {TEXT['read_only']}"
        parts: list[ft.Control] = [ft.Text(name, italic=tab.preview, no_wrap=True)]
        if folder := self.tabs.folder_of(tab):
            muted = ft.Colors.ON_SURFACE_VARIANT
            parts.append(ft.Text(folder, size=12, color=muted, no_wrap=True))
        own = self.root is not None and tab.path.is_relative_to(self.root)
        if tab.dirty:
            parts.append(ft.Text("●"))
        errors, others = self.problems.counts(tab.path.as_uri())
        if errors or others:
            color = ft.Colors.ERROR if errors else ft.Colors.SECONDARY
            parts.append(
                ft.Text(str(errors + others), color=color, size=12, tooltip=summary(errors, others))
            )
        parts.append(
            ft.IconButton(
                ft.Icons.CLOSE,
                icon_size=14,
                tooltip=TEXT["close_tab"],
                on_click=lambda e: self.close(tab),
            )
        )
        return ft.GestureDetector(
            content=ft.Container(
                content=ft.Row(parts, spacing=4, tight=True),
                padding=ft.Padding.only(left=10, right=2),
                tooltip=tab.path.relative_to(self.root).as_posix() if own else str(tab.path),
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST if active else None,
                border=ft.Border.only(
                    top=ft.BorderSide(2, ft.Colors.SECONDARY if active else ft.Colors.TRANSPARENT),
                    right=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT),
                ),
            ),
            on_tap=lambda e: self._on_click(tab),
        )

    def _redraw(self) -> None:
        self._bar.controls = [self._chip(t) for t in self.tabs.tabs]
        self._empty.visible = not self.tabs.tabs
        try:
            self.control.update()
        except RuntimeError:  # not on the page yet
            pass
        self.on_tabs()

    async def _on_click(self, tab: Tab) -> None:
        if self._clicks.again(tab.path):
            self._pin(tab)
        else:
            await self.activate(tab)

    def _pin(self, tab: Tab) -> None:
        self.tabs.pin(tab.path)
        self._redraw()

    # Events from the editor

    def _tab_of(self, uri: str) -> Tab | None:
        return next((t for t in self.tabs.tabs if t.path.as_uri() == uri), None)

    def _on_change(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        tab = self._tab_of(data["uri"])
        if tab is not None:
            self.tabs.set_dirty(tab.path, data["dirty"])
            self._redraw()

    def _on_edit(self, e: ft.Event) -> None:
        # By uri, not by tab: during a rename the tab already has its new path while Monaco
        # still reports the old uri. The server only holds Python documents and ignores others.
        data = json.loads(e.data)
        if self.lsp is not None:
            self.lsp.change(data["uri"], data["changes"])
        tab = self._tab_of(data["uri"])
        if tab is not None and self._breakable(tab.path):
            self.on_edited(tab.path)
        self.on_text()

    async def _ask(self, method: str, params: dict):
        """The server's answer, or an exception (stopped, failed or later than the deadline)."""
        future = asyncio.wrap_future(self.lsp.request(method, params))
        return await asyncio.wait_for(future, COMPLETION_TIMEOUT)

    async def _on_complete(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        tab = self._tab_of(data["uri"])
        items = []
        if self.lsp is not None and tab is not None and _python(tab.path):
            try:
                result = await self._ask("textDocument/completion", _position(data))
                items = result["items"] if isinstance(result, dict) else result or []
                # pylsp labels a call "name()": matching it whole keeps the list open after the
                # call is typed in full, and the list then swallows the Enter.
                items = [{"filterText": i["label"].split("(")[0], **i} for i in items]
            except Exception:  # noqa: BLE001 - no suggestions beats an editor left waiting
                pass
        await self.editor.answer(data["id"], items)

    async def _on_resolve(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        item = data["item"]
        if self.lsp is not None:
            try:
                item = await self._ask("completionItem/resolve", item)
            except Exception:  # noqa: BLE001 - the item as it came still works
                pass
        await self.editor.answer(data["id"], item)

    # Go to definition (spec 2026-12-24-go-to-definition)

    def _library(self, path: Path) -> bool:
        """Code the user reads but doesn't own: outside the project, or installed in its .venv."""
        root = self.root
        return root is not None and (
            not path.is_relative_to(root) or path.is_relative_to(root / ".venv")
        )

    def _target(self, location: dict) -> dict:
        """An LSP location as the editor wants it: our uri, and the text of a file not open."""
        path = uri_path(location["uri"]).resolve()  # pylsp's drive letter is lower case
        tab, text = self.tabs.find(path), None
        if tab is None:
            try:
                text = read_text_file(path).text
            except (TextFileError, OSError):  # going there will tell why
                pass
        uri = (tab.path if tab is not None else path).as_uri()
        return {"uri": uri, "range": location["range"], "text": text}

    async def _on_definition(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        found = []
        if self.lsp is not None and _python(uri_path(data["uri"])):
            try:
                result = await self._ask("textDocument/definition", _position(data))
                found = [self._target(location) for location in result or []]
            except Exception:  # noqa: BLE001 - no definition beats an editor left waiting
                pass
        await self.editor.answer(data["id"], found)

    async def _on_hover(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        text = await self.on_evaluate(data["expression"]) if self.on_evaluate else None
        await self.editor.answer(data["id"], text)

    async def _on_goto(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        origin, to = data["from"], data["to"]
        if await self._go(uri_path(to["uri"]), to["line"], to["column"], to["length"]):
            self._back.append((uri_path(origin["uri"]), origin["line"], origin["column"]))

    async def go_to(self, path: Path, line: int) -> None:
        """Show a line of a file; go_back() returns to where the cursor was."""
        origin = await self.editor.get_position() if self.tabs.active is not None else None
        if await self._go(path, line, 1) and origin is not None:
            self._back.append((uri_path(origin["uri"]), origin["line"], origin["column"]))

    def users_code(self, path: Path) -> bool:
        """The project's own code: not a library, nor generated from a form."""
        return not self._library(path) and not _generated(path)

    async def _go(self, path: Path, line: int, column: int, length: int = 0) -> bool:
        await self.open(path)
        tab = self.tabs.find(path)
        if tab is None:  # open() showed why
            return False
        await self.editor.reveal(tab.path.as_uri(), line, column, length)
        return True

    async def go_back(self) -> None:
        """Return to where the last go to definition left from."""
        if self._back:
            await self._go(*self._back.pop())

    def _lsp(self, method: str, path: Path, *args) -> None:
        """Tell the language server about a Python document of the project (others don't
        concern it: opening a library there would fill Problems with its warnings)."""
        if self.lsp is not None and _python(path) and not self._library(path):
            getattr(self.lsp, method)(path.as_uri(), *args)

    # Breakpoints (spec 2026-12-25-breakpoints)

    def _breakable(self, path: Path) -> bool:
        """The debugger doesn't stop in libraries."""
        return self.breakpoints is not None and _python(path) and not self._library(path)

    async def _set_breakpoints(self, path: Path, lines: list[int]) -> None:
        self.breakpoints.set(path, lines)
        await self._show_breakpoints(path)
        self.on_breakpoints()

    async def _show_breakpoints(self, path: Path) -> None:
        tab = self.tabs.find(path)
        if tab is None:
            return
        lines = self.breakpoints.get(path)
        if not tab.dirty:
            tab.saved_breakpoints = lines
        await self.editor.set_breakpoints(path.as_uri(), lines if self._breakable(path) else None)

    async def _on_breakpoint_click(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        tab = self._tab_of(data["uri"])
        if tab is None or not self._breakable(tab.path):
            return
        line = body_line(await self.editor.get_text(data["uri"]) or "", data["line"])
        lines = set(self.breakpoints.get(tab.path)) ^ {line}
        await self._set_breakpoints(tab.path, list(lines))
        text = TEXT["breakpoint_added" if line in lines else "breakpoint_removed"]
        await self.editor.announce(text.format(line=line))

    def _on_breakpoints_moved(self, e: ft.Event) -> None:
        data = json.loads(e.data)
        tab = self._tab_of(data["uri"])
        if tab is not None and self._breakable(tab.path):
            self.breakpoints.set(tab.path, data["lines"])
            self.on_breakpoints()

    async def toggle_breakpoint(self) -> None:
        """On the cursor's line, which only the editor knows: it answers with a click."""
        if self.tabs.active is not None:
            await self.editor.toggle_breakpoint()

    async def clear_breakpoints(self) -> None:
        for path in list(self.breakpoints.files):
            await self._set_breakpoints(path, [])

    async def breakpoints_landed(self, path: Path, lines: list[int]) -> None:
        """The debugger moved them to lines that can stop."""
        await self._set_breakpoints(path, lines)

    # Diagnostics from the language server (spec 2026-12-13-diagnostics)

    async def show_diagnostics(self, uri: str, diagnostics: list[dict]) -> None:
        if self._tab_of(uri) is None:  # late news about a tab closed since
            return
        if self.problems.set(uri, diagnostics):
            await self.editor.set_markers(uri, diagnostics)
            self._redraw()
            self.on_problems()

    async def clear_diagnostics(self) -> None:
        """The server went away: what it said no longer holds (it says it again on reopen)."""
        uris = self.problems.uris()
        if not uris:
            return
        self.problems.clear()
        for uri in uris:
            # a new server may have said something while the others were cleared
            if self._tab_of(uri) is not None and uri not in self.problems.uris():
                await self.editor.set_markers(uri, [])
        self._redraw()
        self.on_problems()

    def _forget(self, path: Path) -> None:
        """A document left the editor: its markers went with its model."""
        if self.problems.clear(path.as_uri()):
            self.on_problems()

    async def _on_shortcut(self, e: ft.Event) -> None:
        key = json.loads(e.data)["key"]
        if key == "ctrl+s":
            await self.save()
        elif key == "ctrl+w" and self.tabs.active is not None:
            await self.close(self.tabs.active)
        elif key == "ctrl+shift+f" and self.on_find_in_files is not None:
            await self.on_find_in_files()
        elif key == "alt+left":
            await self.go_back()
        elif key == "f9":
            await self.toggle_breakpoint()
        elif key in self.commands:
            await self.commands[key]()

    # Opening and switching

    async def _keep_typed_preview(self) -> None:
        """Pin the preview tab when it has text the change event has not told about yet."""
        old = next((t for t in self.tabs.tabs if t.preview and not t.read_only), None)
        if old is None:
            return
        try:
            text = await self.text_of(old.path)
            typed = text is not None and text != read_text_file(old.path).text
        except (TextFileError, OSError, RuntimeError):  # gone from the disk, or no client
            typed = False
        if typed:
            old.preview = False

    async def open(self, path: Path, preview: bool = True) -> None:
        if preview and self.tabs.find(path) is None:
            await self._keep_typed_preview()
        tab = self.tabs.find(path)
        if tab is not None:
            self.tabs.open(path, preview)
            await self.editor.show_document(tab.path.as_uri())
            self._redraw()
            await self._check(tab)
            return
        try:
            file = read_text_file(path)
        except (TextFileError, OSError) as exc:
            show_message(self.page, str(exc))
            return
        tab, replaced = self.tabs.open(path, preview)
        tab.bom, tab.eol, tab.signature = file.bom, file.eol, file.signature
        # the designer edits the .pydeiform (a search hit opens it here only to look at)
        tab.read_only = path.suffix == ".pydeiform" or _generated(path) or self._library(path)
        if replaced is not None:
            await self.editor.close_document(replaced.path.as_uri())
            self._lsp("close", replaced.path)
            self._forget(replaced.path)
        language = language_for(path.name)
        await self.editor.open_document(path.as_uri(), file.text, language, tab.read_only)
        if self._breakable(path):
            await self._show_breakpoints(path)
        self._lsp("open", path, file.text)
        self._redraw()

    async def activate(self, tab: Tab) -> None:
        if tab not in self.tabs.tabs:
            return
        self.tabs.active = tab
        await self.editor.show_document(tab.path.as_uri())
        self._redraw()
        await self._check(tab)

    # Between sessions (spec 2026-12-26-session-explorer)

    def session(self) -> str:
        """The tabs of the project's files, to open again next time."""

        def name(tab: Tab) -> str:
            return tab.path.relative_to(self.root).as_posix()

        tabs = [t for t in self.tabs.tabs if not self._library(t.path)]
        active = self.tabs.active
        return json.dumps(
            {
                "tabs": [[name(t), t.preview] for t in tabs],
                "active": name(active) if active in tabs else None,
            }
        )

    async def restore_session(self, text: str | None) -> None:
        try:
            data = json.loads(text or "{}")
            tabs = [(self.root / name, bool(preview)) for name, preview in data["tabs"]]
            active = self.root / (data["active"] or "")
        except (ValueError, TypeError, KeyError):  # none, or damaged
            return
        for path, preview in tabs:
            if path.is_file():
                await self.open(path, preview)
        tab = self.tabs.find(active)
        if tab is not None:
            await self.activate(tab)

    # Edits from the designer

    async def text_of(self, path: Path) -> str | None:
        """The text of the tab showing `path` (unsaved changes included); None if not open."""
        if self.tabs.find(path) is None:
            return None
        return await self.editor.get_text(path.as_uri())

    async def insert(self, path: Path, line: int, text: str) -> None:
        """Insert into the open tab of `path` as an edit; the file on disk is not touched."""
        await self.editor.insert_text(path.as_uri(), line, text)
        self.tabs.set_dirty(path, True)
        self._redraw()

    async def edit(self, path: Path, edits: list[dict]) -> None:
        """Replace ranges in the open tab of `path`; the file on disk is not touched."""
        await self.editor.edit_text(path.as_uri(), edits)
        self.tabs.set_dirty(path, True)
        self._redraw()

    # Find and replace in files (spec 2026-12-26-find-replace)

    def is_open(self, path: Path) -> bool:
        return self.tabs.find(path) is not None

    async def unsaved_texts(self) -> dict[Path, str]:
        """The text of the tabs that differ from the disk."""
        texts = {t.path: await self.text_of(t.path) for t in self.tabs.dirty_tabs()}
        return {path: text for path, text in texts.items() if text is not None}

    async def replace(self, path: Path, matches: list[Match], template: str, regex: bool) -> bool:
        """Replace the matches found in `path`: in its tab, or on disk when it is not open.
        False, with nothing replaced, when the text is not the one searched."""
        text = await self.text_of(path)
        if text is not None:
            if replace_matches(text, matches, template, regex) is None:
                return False
            edits = [
                {
                    "line": m.line,
                    "column": m.column,
                    "length": m.length,
                    "text": replacement(m.found, template, regex),
                }
                for m in matches
            ]
            await self.edit(path, edits)
            return True
        file = read_text_file(path)
        new = replace_matches(file.text, matches, template, regex)
        if new is None:
            return False
        write_text_file(path, new, file.bom, file.eol)
        if self._breakable(path):
            self.on_edited(path)
        return True

    # Saving and closing

    async def save(self, tab: Tab | None = None) -> bool:
        """Save a tab (the active one by default). False when cancelled or failed."""
        tab = tab or self.tabs.active
        if tab is None or tab.read_only or not (tab.dirty or tab.deleted):
            return True
        on_disk = disk_signature(tab.path)
        if not tab.deleted and on_disk is not None and on_disk != tab.signature:
            options = [TEXT["overwrite"], TEXT["reload"], TEXT["cancel"]]
            message = TEXT["overwrite_prompt"].format(name=tab.path.name)
            choice = await choose(self.page, TEXT["changed_on_disk_title"], message, options)
            if choice == 1:
                await self._reload(tab)
                return True
            if choice != 0:
                return False
        uri = tab.path.as_uri()
        try:
            text = await self.editor.get_text(uri)
        except (RuntimeError, TimeoutError):  # the client is gone or stuck
            text = None
        if text is None:
            show_message(self.page, TEXT["save_no_answer"].format(name=tab.path.name))
            return False
        try:
            tab.signature = write_text_file(tab.path, text, tab.bom, tab.eol)
        except OSError as exc:
            show_message(self.page, str(exc))
            return False
        # ponytail: keys typed between get_text and mark_saved count as saved; a version check
        # in the bridge would close that window if it ever matters.
        await self.editor.mark_saved(uri)
        self._lsp("save", tab.path)
        tab.dirty = tab.deleted = False
        if self.breakpoints is not None:
            tab.saved_breakpoints = self.breakpoints.get(tab.path)
        self._redraw()
        return True

    async def save_all(self) -> bool:
        # a clean tab of a file deleted outside is not recreated; only an explicit Save does
        for tab in [t for t in self.tabs.tabs if t.dirty]:
            if not await self.save(tab):
                return False
        return True

    async def close(self, tab: Tab) -> bool:
        """Close a tab, asking first when it has changes. False when cancelled."""
        if tab not in self.tabs.tabs:
            return True
        if tab.dirty:
            options = [TEXT["save"], TEXT["dont_save"], TEXT["cancel"]]
            message = TEXT["save_changes"].format(name=tab.path.name)
            choice = await choose(self.page, TEXT["save_changes_title"], message, options)
            if choice == 0:
                if not await self.save(tab):
                    return False
            elif choice != 1:
                return False
            else:
                self._discard(tab)
        active = self.tabs.close(tab.path)
        await self.editor.close_document(tab.path.as_uri())
        self._lsp("close", tab.path)
        self._forget(tab.path)
        if active is not None:
            await self.editor.show_document(active.path.as_uri())
        self._redraw()
        return True

    def _discard(self, tab: Tab) -> None:
        """The edits that moved its breakpoints are gone: back to the lines of the saved text."""
        if self._breakable(tab.path):
            self.breakpoints.set(tab.path, tab.saved_breakpoints)
            self.on_breakpoints()

    def discard_changes(self) -> None:
        """The Studio is closing without saving."""
        for tab in self.tabs.dirty_tabs():
            self._discard(tab)

    def dirty_names(self) -> list[str]:
        return [t.path.name for t in self.tabs.dirty_tabs()]

    def dirty_within(self, paths: list[Path]) -> list[str]:
        """The names of the changed tabs that removing `paths` would close."""
        tabs = self.tabs.dirty_tabs()
        return [t.path.name for t in tabs if any(t.path.is_relative_to(p) for p in paths)]

    # Changes made outside the Studio

    async def check_disk(self) -> None:
        for tab in list(self.tabs.tabs):
            await self._check(tab)

    async def _check(self, tab: Tab) -> None:
        if self._checking:
            return
        on_disk = disk_signature(tab.path)
        if tab.deleted != (on_disk is None):
            tab.deleted = on_disk is None
            self._redraw()
        if on_disk is None or on_disk in (tab.signature, tab.unreadable):
            return
        if not tab.dirty:
            await self._reload(tab)
            return
        self._checking = True
        try:
            options = [TEXT["reload"], TEXT["keep_mine"]]
            message = TEXT["changed_on_disk"].format(name=tab.path.name)
            choice = await choose(self.page, TEXT["changed_on_disk_title"], message, options)
        finally:
            self._checking = False
        if choice == 0:
            await self._reload(tab)
        else:
            tab.signature = on_disk  # keep mine: don't ask again for this change
        self._redraw()

    async def _reload(self, tab: Tab) -> None:
        try:
            file = read_text_file(tab.path)
        except (TextFileError, OSError) as exc:
            # keep the old signature, so saving over this change still asks
            tab.unreadable = disk_signature(tab.path)
            show_message(self.page, str(exc))
            return
        tab.bom, tab.eol, tab.signature = file.bom, file.eol, file.signature
        await self.editor.replace_text(tab.path.as_uri(), file.text)
        tab.dirty = False
        self._redraw()

    # Explorer operations

    async def renamed(self, old: Path, new: Path) -> None:
        moved = self.tabs.rename(old, new)
        if self.breakpoints is not None:
            self.breakpoints.rename(old, new)
            for path in [p for p in self.breakpoints.files if not _python(p)]:
                self.breakpoints.set(path, [])
            self.on_breakpoints()
        for before, after in moved:
            await self.editor.rename_document(
                before.as_uri(), after.as_uri(), language_for(after.name)
            )
            # Monaco keeps the model, markers included: clear them under the new uri (a
            # Python file gets fresh ones from the server's next publish)
            if self.problems.clear(before.as_uri()):
                await self.editor.set_markers(after.as_uri(), [])
                self.on_problems()
            if self.breakpoints is not None:
                await self._show_breakpoints(after)
            if _python(before) and _python(after):
                self._lsp("rename", before, after.as_uri())
            elif _python(before):
                self._lsp("close", before)
            elif _python(after) and self.lsp is not None:
                self._lsp("open", after, await self.editor.get_text(after.as_uri()))
        self._redraw()

    async def deleted(self, paths: list[Path]) -> None:
        for tab in self.tabs.remove(paths):
            await self.editor.close_document(tab.path.as_uri())
            self._lsp("close", tab.path)
            self._forget(tab.path)
        if self.breakpoints is not None:
            self.breakpoints.remove(paths)
            self.on_breakpoints()
        if self.tabs.active is not None:
            await self.editor.show_document(self.tabs.active.path.as_uri())
        self._redraw()
