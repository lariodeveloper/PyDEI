"""Debugging from the main window: the buttons, the status text and the current line
(spec 2026-12-25-debug-controls)."""

import asyncio
from collections.abc import Callable
from concurrent.futures import Future
from pathlib import Path

import flet as ft

from .bottom_panel import DEBUG
from .debug_panel import DebugPanel
from .debugger import Debugger, DebuggerError, Stop
from .dialogs import show_text
from .editor_area import EditorArea
from .foreground import allow_foreground
from .runner import AppRunner
from .strings import TEXT

RESUME_DELAY = 0.15  # seconds; a step stops again sooner than this, and the screen doesn't blink

_MESSAGE_CUT = 1000  # characters; the console gets the whole error
_ERRORS_KEY = "stop_on_errors"


class DebugControls:
    """Joins the Debugger, whose callbacks come on its own threads, to the page and the editor.

    `refresh` redraws the main window's run controls, which include these.
    """

    def __init__(
        self,
        studio,
        page: ft.Page,
        editor: EditorArea,
        runner: AppRunner,
        refresh: Callable[[], None],
    ) -> None:
        self.studio = studio
        self.page = page
        self.editor = editor
        self.runner = runner
        self._redraw = refresh
        self.debugger = Debugger(runner, self.on_stopped, self.on_resumed, self.on_breakpoints)
        self.panel = DebugPanel(
            self._query, self.show_line, lambda name, text: show_text(page, name, text)
        )
        self.panel.errors.value = studio.prefs.get(_ERRORS_KEY) != "no"
        self.panel.errors.on_change = self.errors_changed
        self._stop: Stop | None = None  # the pause on the screen; the debugger's may be newer
        self._pausing = False  # asked, but the app is idle: it stops at its next event
        self._edited: set[Path] = set()  # files whose text isn't what the app runs
        self._sent: dict[Path, list[int]] = {}  # the breakpoints the debugger has
        self.pause_button = self._button("pause", ft.Icons.PAUSE, self._pause)
        self.continue_button = self._button(
            "continue", ft.Icons.PLAY_ARROW, self._command("resume")
        )
        self.step_buttons = [
            self._button("step_over", ft.Icons.REDO, self._command("step_over")),
            self._button("step_into", ft.Icons.SOUTH, self._command("step_into")),
            self._button("step_out", ft.Icons.NORTH, self._command("step_out")),
        ]
        self.buttons = ft.Row(
            [
                ft.VerticalDivider(width=9),
                self.pause_button,
                self.continue_button,
                *self.step_buttons,
            ],
            spacing=2,
            height=28,
            visible=False,
        )

    def _button(self, name: str, icon: ft.Icons, on_click) -> ft.TextButton:
        return ft.TextButton(
            TEXT[name],
            icon=icon,
            tooltip=TEXT[f"{name}_tip"],
            on_click=on_click,
            disabled=True,
            height=28,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=4),
                padding=ft.Padding.symmetric(horizontal=8),
                text_style=ft.TextStyle(size=13),
                icon_size=16,
            ),
        )

    # What the user sees

    @property
    def active(self) -> bool:
        """The running app is under the debugger."""
        return self.runner.is_running() and self.runner.debug_port is not None

    def refresh(self) -> None:
        """Match the buttons to the app; the caller updates the page."""
        paused = self.active and self._stop is not None
        self.buttons.visible = self.active
        self.pause_button.visible = not paused
        self.pause_button.disabled = not self.active or paused or self._pausing
        self.continue_button.visible = paused
        for button in (self.continue_button, *self.step_buttons):
            button.disabled = not paused

    def status(self) -> str:
        if not self.active:
            return TEXT["running"]
        if self._stop is not None:
            text = TEXT["paused"].format(place=self._place(self._stop))
        else:
            text = TEXT["pausing" if self._pausing else "debugging"]
        return f"{text} · {TEXT['code_changed']}" if self._edited else text

    def _place(self, stop: Stop) -> str:
        if stop.path is None:
            return TEXT["paused_unknown"]
        text = TEXT["stopped_by" if stop.error else "paused_at"]
        return text.format(name=stop.path.name, line=stop.line, error=stop.error)

    def _filters(self) -> list[str]:
        """What left the user's code; the runtime catches the errors of events after that."""
        return ["userUnhandled"] if self.panel.errors.value else []

    def errors_changed(self, e: ft.Event | None) -> None:
        self.studio.prefs.set(_ERRORS_KEY, "yes" if self.panel.errors.value else "no")
        self.debugger.set_exceptions(self._filters())

    # Commands

    async def start(self) -> None:
        """(Re)start the app under the debugger, with the project's breakpoints."""
        self._stop = None
        self._pausing = False
        # saved before the run, but the environment may have taken a while since
        self._edited = {tab.path for tab in self.editor.tabs.tabs if tab.dirty}
        self._sent = dict(self.editor.breakpoints.files)
        await asyncio.to_thread(self.debugger.start, self._sent, self._filters())

    async def _ask(self, future: Future) -> bool:
        try:
            await asyncio.wrap_future(future)
        except DebuggerError:  # the app moved on, ended or is still starting: nothing to do
            return False
        return True

    async def _query(self, command: str, **arguments: object) -> dict | None:
        try:
            return await asyncio.wrap_future(self.debugger.request(command, **arguments))
        except DebuggerError:  # it runs again, or there is no such name
            return None

    def _command(self, name: str):
        async def run(e: ft.Event | None) -> None:
            await self._ask(getattr(self.debugger, name)())

        return run

    async def _pause(self, e: ft.Event | None) -> None:
        self._pausing = True
        if not await self._ask(self.debugger.pause()):
            self._pausing = False
        self._redraw()

    # From the debugger, on its threads

    def _soon(self, handler, *args) -> None:
        if not self.studio.closing:
            self.page.run_task(handler, *args)

    def on_stopped(self, stop: Stop) -> None:
        self._soon(self._show_stop, stop)

    def on_resumed(self) -> None:
        self._soon(self._show_resumed)

    def on_breakpoints(self, path: Path, lines: list[int]) -> None:
        self._soon(self._landed, path, lines)

    async def _show_stop(self, stop: Stop) -> None:
        def over() -> bool:
            return self.debugger.stopped is not stop

        if over():
            return
        if self._stop is None:  # not at each step: the user may have gone to the console
            self.studio.bottom.show_tab(DEBUG)
        self._stop = stop
        self._pausing = False
        self._redraw()
        allow_foreground()  # the user is in the app's window
        try:
            await self.page.window.to_front()
        except (RuntimeError, TimeoutError):  # the client is gone
            pass
        if stop.path is not None:
            await self.editor.open(stop.path)
            tab = self.editor.tabs.find(stop.path)
            if over():
                return
            if tab is not None:  # else open() showed why
                uri = tab.path.as_uri()
                error = ": ".join(part for part in (stop.error, stop.text) if part)
                message = error[:_MESSAGE_CUT] if stop.error else None
                await self.editor.editor.set_current_line(uri, stop.line, message)
                await self.editor.editor.reveal(uri, stop.line, 1, 0)
                said = [self._place(stop), message] if message else [self._place(stop)]
                await self.editor.editor.announce(". ".join(said))
        await self.panel.show(stop.thread_id)

    async def show_line(self, path: Path, line: int) -> None:
        """Go to a level of the call stack; the highlight stays where the app stopped."""
        await self.editor.open(path)
        tab = self.editor.tabs.find(path)
        if tab is not None:
            await self.editor.editor.reveal(tab.path.as_uri(), line, 1, 0)

    async def _show_resumed(self) -> None:
        await asyncio.sleep(RESUME_DELAY)
        if self.debugger.stopped is None:
            self._stop = None
            self.panel.clear()
            await self.editor.editor.set_current_line(None)
            self._redraw()

    # Breakpoints and edits while the app runs

    def edited(self, path: Path) -> None:
        if path not in self._edited:
            self._edited.add(path)
            if self.active:
                self._redraw()

    def sync_breakpoints(self) -> None:
        """Tell the running app about the breakpoints that changed."""
        if not self.active:
            return
        files = self.editor.breakpoints.files
        for path in [*files, *(p for p in self._sent if p not in files)]:
            lines, sent = self.editor.breakpoints.get(path), self._sent.get(path, [])
            # Moved by an edit: the app runs the old text, where they are still right.
            moved = path in self._edited and len(lines) == len(sent)
            if lines != sent and not moved:
                self._sent[path] = lines
                self.debugger.set_breakpoints(path, lines)

    async def _landed(self, path: Path, lines: list[int]) -> None:
        """Move the marks to the lines that can stop, unless they changed since."""
        sent = self._sent.get(path, [])
        if (
            path in self._edited
            or len(lines) != len(sent)
            or self.editor.breakpoints.get(path) != sent
        ):
            return
        landed = sorted(set(lines))
        if landed != sent:
            self._sent[path] = landed  # it has them there: don't send again
            await self.editor.breakpoints_landed(path, landed)
