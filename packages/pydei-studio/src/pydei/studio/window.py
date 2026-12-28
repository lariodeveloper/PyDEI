"""The Studio: two windows (main and designer) in one process, sharing one state.

Flet has no API to open a second window, so each window is its own `ft.run_async` app on the
same asyncio loop (spec 2026-12-09-project-explorer). Both see the same Python objects.
"""

import asyncio
import subprocess
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.core import FormError
from pydei.designer import CodeEditError, user_path

from .bottom_panel import BottomPanel
from .code_sync import CodeSync
from .dialogs import choose, show_error, show_message
from .event_flow import open_event_method
from .lsp import LanguageServer
from .preferences import Preferences
from .runner import AppRunner, kill_tree
from .state import StudioState
from .strings import TEXT
from .theme import MODES, apply_theme, is_dark


async def _nothing() -> None: ...


class Studio:
    """What both windows share. `state` and `runner` exist once the main window loaded the
    project; then `ready` is set (also when loading failed, with `failed` True).

    Without a `project_path` the main window shows the start screen first; `new_project` starts
    it at New Project."""

    def __init__(self, project_path: Path | None, new_project: bool = False) -> None:
        self.project_path = project_path
        self.new_project = new_project
        self.trusted = False  # the code of the project may run (RF-003)
        self.state: StudioState | None = None
        self.runner: AppRunner | None = None
        self.lsp: LanguageServer | None = None
        self.editor = None  # EditorArea of the main window
        self.main_page: ft.Page | None = None
        self.designer_page: ft.Page | None = None
        self.ready = asyncio.Event()
        self.failed = False
        self.designer_built = False  # the designer window has its layout
        self.closing = False
        self.sync_process: subprocess.Popen | None = None
        # Set by the main window: redraws Run/Stop/Restart, reloads the explorer.
        self.refresh_run_controls: Callable[[], None] = lambda: None
        self.files_changed: Callable[[], None] = lambda: None
        # looks for what other programs did to the files
        self.check_disk: Callable[[], Awaitable[None]] = _nothing
        self.form_renamed: Callable[[Path, Path], None] = lambda old, new: None
        self.event_lock = asyncio.Lock()  # one event flow at a time: no double insert
        self.sync = CodeSync(self)
        self.request_close: Callable = lambda e=None: None  # set by the main window
        self.theme_mode = ft.ThemeMode.SYSTEM  # read from the preferences by the main window
        self.prefs: Preferences | None = None  # set by the main window
        self.on_theme: Callable[[], None] = lambda: None  # set by the main window: swaps the logo
        self.bottom = BottomPanel(on_exit_flushed=self._on_app_exit)

    def _on_app_exit(self) -> None:
        self.refresh_run_controls()
        self.main_page.run_task(self.check_disk)  # the app may have written files

    async def can_discard(self, page: ft.Page) -> bool:
        """Ask to save the changed form before another one takes its place."""
        if self.state is None or not self.state.dirty:
            return True
        options = [TEXT["save"], TEXT["dont_save"], TEXT["cancel"]]
        message = TEXT["save_changes"].format(name=self.state.form_path.name)
        choice = await choose(page, TEXT["save_changes_title"], message, options)
        if choice == 0:
            return await self._save_form(page)
        return choice == 1

    async def _save_form(self, page: ft.Page) -> bool:
        """Save the form; when that fails, show why and return False."""
        try:
            self.save()
        except OSError as exc:
            await show_error(page, TEXT["error"], str(exc))
            return False
        return True

    async def can_close(self, page: ft.Page) -> bool:
        """Ask to save the changed tabs and form before closing the Studio."""
        if self.state is None:  # still loading the project: nothing to lose
            return True
        names = self.editor.dirty_names() if self.editor is not None else []
        if self.state.dirty and self.state.form_path is not None:
            names.append(self.state.form_path.name)
        if not names:
            return True
        options = [TEXT["save_all"], TEXT["dont_save"], TEXT["cancel"]]
        message = TEXT["close_studio"].format(names="\n".join(names))
        choice = await choose(page, TEXT["save_changes_title"], message, options)
        if choice == 0:
            if not await self._save_form(page):
                return False
            return self.editor is None or await self.editor.save_all()
        if choice == 1 and self.editor is not None:
            self.editor.discard_changes()
        return choice == 1

    def save(self) -> None:
        if self.state.doc is not None:
            self.state.save()
            self.files_changed()

    async def open_form(self, page: ft.Page, path: Path) -> None:
        """Open a form in the designer (asking to discard changes) and bring it to the front."""
        if path != self.state.form_path:
            if not await self.can_discard(page):
                return
            try:
                warnings = self.state.open_form(path)
            except (FormError, OSError) as exc:
                await show_error(page, TEXT["cannot_open_form"].format(name=path.name), str(exc))
                return
            if warnings:
                text = "; ".join(f"{w.path}: {w.message}" for w in warnings)
                show_message(page, TEXT["form_warnings"].format(warnings=text))
        await self.show_designer()

    async def open_event_method(
        self, node_id: str, event: str, method_name: str, is_async: bool
    ) -> bool:
        """Add the event's method if missing and show it in the editor (main window in front).
        False: it could not."""
        if self.editor is None:
            show_message(self.designer_page, TEXT["still_starting"])
            return False
        async with self.event_lock:
            try:
                created = await open_event_method(
                    self.state,
                    self.editor,
                    node_id,
                    event,
                    method_name,
                    is_async,
                    self.sync.refresh,
                )
            except (CodeEditError, OSError) as exc:
                await show_error(self.designer_page, TEXT["error"], str(exc))
                return False
        text = TEXT["event_created" if created else "event_opened"]
        file = user_path(self.state.form_path).name
        show_message(self.designer_page, text.format(method=method_name, file=file))
        try:
            await self.main_page.window.to_front()
        except (RuntimeError, TimeoutError):  # the main client is gone
            pass
        return True

    async def set_theme(self, mode: ft.ThemeMode) -> None:
        """Restyle both windows and the code editor, and remember the choice."""
        self.theme_mode = mode
        for page in (self.main_page, self.designer_page):
            if page is not None:
                apply_theme(page, mode)
        self._restyle()
        if self.prefs is not None:
            key = next(k for k, m in MODES.items() if m == mode)
            self.prefs.set("theme", key)

    def system_theme_changed(self) -> None:
        """Windows switched between light and dark: Flet restyles the windows by itself, but
        not the code editor and the logo."""
        if self.theme_mode == ft.ThemeMode.SYSTEM:
            self._restyle()

    def _restyle(self) -> None:
        if self.editor is not None:
            self.editor.editor.dark = is_dark(self.main_page)
        self.on_theme()
        for page in (self.main_page, self.designer_page):
            if page is not None:
                page.update()

    async def show_designer(self) -> None:
        if not self.designer_built:  # still starting: it shows up by itself
            return
        window = self.designer_page.window
        window.visible = True
        self.designer_page.update()
        try:
            await window.to_front()
        except (RuntimeError, TimeoutError):  # the designer client is gone
            pass

    async def close(self) -> None:
        """Stop everything and destroy both windows; both `run_async` calls then return."""
        self.closing = True
        if not self.ready.is_set():  # closed while loading: release the designer window
            self.failed = True
            self.ready.set()
        if self.sync_process is not None and self.sync_process.poll() is None:
            kill_tree(self.sync_process)  # don't keep the Studio alive waiting for uv
        if self.runner is not None:
            await asyncio.to_thread(self.runner.stop)  # the app may take a few seconds to close
        if self.lsp is not None:
            await asyncio.to_thread(self.lsp.stop)  # up to a few seconds if pylsp is stuck
        for page in (self.designer_page, self.main_page):
            if page is None:
                continue
            try:
                await page.window.destroy()
            except (RuntimeError, TimeoutError):  # that window is already gone
                pass


async def run_studio(project_path: Path | None, new_project: bool = False) -> None:
    from . import designer_window, main_window  # they import this module

    studio = Studio(project_path, new_project)

    async def main_app(page: ft.Page) -> None:
        await main_window.main(page, studio)

    async def designer_app(page: ft.Page) -> None:
        await designer_window.main(page, studio)

    async def open_designer() -> None:
        await studio.ready.wait()  # no designer window without a project
        if not studio.failed:
            await ft.run_async(designer_app)

    await asyncio.gather(ft.run_async(main_app), open_designer())
