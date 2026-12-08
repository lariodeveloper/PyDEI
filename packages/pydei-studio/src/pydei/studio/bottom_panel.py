"""Bottom panel with tabs (spec 2026-12-08-run-console). Today it has one tab: Console."""

import asyncio
import queue
import traceback
from collections.abc import Callable

import flet as ft

from .console import ConsoleBuffer
from .strings import TEXT

_HEIGHT = 200
_FLUSH_SECONDS = 0.1
_EXIT = "exit"


def _line(kind: str, text: str) -> ft.Text:
    style = {
        "err": {"color": ft.Colors.ERROR},
        "info": {"color": ft.Colors.ON_SURFACE_VARIANT, "italic": True},
    }.get(kind, {})
    return ft.Text(text, font_family="Consolas", size=12, **style)


class BottomPanel:
    """write() can be called from any thread; flush_loop() draws the lines in batches."""

    def __init__(self, on_exit_flushed: Callable[[], None]) -> None:
        self._on_exit_flushed = on_exit_flushed
        self._queue: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()
        self._buffer = ConsoleBuffer()
        self._console = ft.ListView(auto_scroll=True, spacing=0, expand=True)
        # A new tab is one more Tab here and one more control in the TabBarView.
        # SelectionArea lets one drag select (and Ctrl+C copy) many lines at once.
        console_tab = ft.SelectionArea(content=self._console, expand=True)
        self._view = ft.TabBarView(controls=[console_tab], expand=True)
        self._toggle = ft.IconButton(
            ft.Icons.EXPAND_MORE, on_click=lambda e: self._set_open(not self._open)
        )
        clear = ft.IconButton(
            ft.Icons.DELETE_SWEEP, tooltip=TEXT["clear"], on_click=lambda e: self.clear()
        )
        header = ft.Row(
            [
                ft.TabBar(
                    tabs=[ft.Tab(label=TEXT["console"])],
                    tab_alignment=ft.TabAlignment.START,
                    expand=True,
                ),
                clear,
                self._toggle,
            ],
            spacing=0,
        )
        self.control = ft.Container(
            content=ft.Tabs(length=1, content=ft.Column([header, self._view], spacing=0)),
            height=_HEIGHT,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        )
        self._open = True

    def _set_open(self, open_: bool) -> None:
        self._open = open_
        self._view.visible = open_
        self.control.height = _HEIGHT if open_ else None
        self._toggle.icon = ft.Icons.EXPAND_MORE if open_ else ft.Icons.EXPAND_LESS
        self.control.update()

    def expand(self) -> None:
        if not self._open:
            self._set_open(True)

    def write(self, kind: str, text: str = "") -> None:
        """Queue a line ("out", "err", "info"), or "exit" to call on_exit_flushed in order."""
        self._queue.put((kind, text))

    def clear(self) -> None:
        self._buffer.clear()
        self._console.controls.clear()
        self._console.update()

    def _drain(self) -> tuple[bool, bool]:
        """Move queued lines to the buffer and the list; returns (lines added, exit seen)."""
        fresh: list[tuple[str, str]] = []
        exited = False
        while not self._queue.empty():
            kind, text = self._queue.get()
            if kind == _EXIT:
                exited = True
                continue
            self._buffer.append(kind, text)
            fresh.append((kind, text))
        # A flood can queue far more lines than the console keeps: build controls only for those.
        fresh = fresh[-self._buffer.max_lines :]
        controls = self._console.controls
        controls.extend(_line(kind, text) for kind, text in fresh)
        del controls[: max(0, len(controls) - self._buffer.max_lines)]
        return bool(fresh), exited

    async def flush_loop(self) -> None:
        while True:
            await asyncio.sleep(_FLUSH_SECONDS)
            try:
                added, exited = self._drain()
                if added:
                    self._console.update()
                if exited:
                    self._on_exit_flushed()
            except Exception:
                # One bad batch must not end the console for the rest of the session.
                traceback.print_exc()
