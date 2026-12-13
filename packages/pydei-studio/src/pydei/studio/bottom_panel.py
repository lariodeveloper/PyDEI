"""Bottom panel with tabs (spec 2026-12-08-run-console). Today it has one tab: Console."""

import asyncio
import queue
import time
import traceback
from collections.abc import Callable

import flet as ft

from .strings import TEXT
from .theme import CODE_FONT

_HEIGHT = 200
_FLUSH_SECONDS = 0.1
_MAX_LINES = 5000
# Consecutive lines of one kind share one Text: a flood makes ~50 controls, not 5 000.
_BLOCK_LINES = 100
_EXIT = "exit"


def _block(kind: str) -> ft.Text:
    style = {
        "err": {"color": ft.Colors.ERROR},
        "info": {"color": ft.Colors.ON_SURFACE_VARIANT, "italic": True},
    }.get(kind, {})
    return ft.Text("", font_family=CODE_FONT, size=12, **style)


class BottomPanel:
    """write() can be called from any thread; flush_loop() draws the lines in batches."""

    def __init__(self, on_exit_flushed: Callable[[], None]) -> None:
        self._on_exit_flushed = on_exit_flushed
        self._queue: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()
        # (kind, lines) of each Text in the console, oldest first.
        self._blocks: list[tuple[str, list[str]]] = []
        self._total = 0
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
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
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
        self._blocks.clear()
        self._total = 0
        self._console.controls.clear()
        self._console.update()

    def _drain(self) -> tuple[bool, bool]:
        """Move queued lines to the console; returns (lines added, exit seen)."""
        fresh: list[tuple[str, str]] = []
        exited = False
        while not self._queue.empty():
            kind, text = self._queue.get()
            if kind == _EXIT:
                exited = True
            else:
                fresh.append((kind, text))
        blocks, controls = self._blocks, self._console.controls
        changed: set[int] = set()  # indexes into blocks, counted from the end
        for kind, text in fresh[-_MAX_LINES:]:
            if not blocks or blocks[-1][0] != kind or len(blocks[-1][1]) >= _BLOCK_LINES:
                blocks.append((kind, []))
                controls.append(_block(kind))
                changed = {i + 1 for i in changed}
            blocks[-1][1].append(text)
            changed.add(0)
            self._total += 1
        while self._total > _MAX_LINES:
            excess = self._total - _MAX_LINES
            lines = blocks[0][1]
            if len(lines) <= excess:
                blocks.pop(0)
                controls.pop(0)
                self._total -= len(lines)
            else:
                del lines[:excess]
                self._total -= excess
                changed.add(len(blocks) - 1)
        for back in changed:
            if back < len(blocks):
                controls[-1 - back].value = "\n".join(blocks[-1 - back][1])
        return bool(fresh), exited

    async def flush_loop(self) -> None:
        delay = _FLUSH_SECONDS
        while True:
            await asyncio.sleep(delay)
            started = time.perf_counter()
            try:
                added, exited = self._drain()
                if added:
                    self._console.update()
                if exited:
                    self._on_exit_flushed()
            except Exception:
                # One bad batch must not end the console for the rest of the session.
                traceback.print_exc()
            # A slow batch (a flood of output) waits longer, so the UI always has time left.
            delay = max(_FLUSH_SECONDS, 3 * (time.perf_counter() - started))
