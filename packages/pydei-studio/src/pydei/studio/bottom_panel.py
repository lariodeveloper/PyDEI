"""Bottom panel with tabs (spec 2026-12-08-run-console): Console, and Problems
(spec 2026-12-13-diagnostics) and Debug (spec 2026-12-25-debug-variables)."""

import asyncio
import queue
import time
import traceback
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path

import flet as ft

from .console_text import split_styles
from .problems import ERROR, Problem
from .strings import TEXT
from .theme import CODE_FONT
from .tracebacks import Link, split_links

CONSOLE, _PROBLEMS, DEBUG = range(3)  # the tabs
_HEIGHT = 200  # until the user drags the border
_MAX_PROBLEMS = 500  # rows; the count in the tab has them all
_MIN_HEIGHT = 80
_FLUSH_SECONDS = 0.1
_MAX_LINES = 5000
# Consecutive lines of one kind share one Text: a flood makes ~50 controls, not 5 000.
_BLOCK_LINES = 100
_EXIT = "exit"
_COLOURS = {
    "red": ft.Colors.ERROR,
    "green": ft.Colors.TERTIARY_FIXED,
    "yellow": ft.Colors.SECONDARY_FIXED,
    "blue": ft.Colors.PRIMARY,
    "purple": ft.Colors.PRIMARY_FIXED,
    "cyan": ft.Colors.TERTIARY_FIXED_DIM,
    "grey": ft.Colors.ON_SURFACE_VARIANT,
}


def _block(kind: str) -> ft.Text:
    style = {
        "err": {"color": _COLOURS["red"]},
        "warn": {"color": _COLOURS["yellow"]},
        "ok": {"color": _COLOURS["green"]},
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
        self._problems = ft.ListView(spacing=0, expand=True)
        self._problems_tab = ft.Tab(label=TEXT["problems"])
        self.debug_view = ft.Container(expand=True)  # the main window fills it
        self._view = ft.TabBarView(
            controls=[console_tab, self._problems, self.debug_view], expand=True
        )
        self._toggle = ft.IconButton(
            ft.Icons.EXPAND_MORE, on_click=lambda e: self._set_open(not self._open)
        )
        clear = self._clear = ft.IconButton(
            ft.Icons.DELETE_SWEEP, tooltip=TEXT["clear"], on_click=lambda e: self.clear()
        )
        self._copy = ft.IconButton(
            ft.Icons.CONTENT_COPY,
            icon_size=20,
            tooltip=TEXT["copy_all"],
            on_click=lambda e: self.copy_all(),
        )
        header = ft.Row(
            [
                ft.TabBar(
                    tabs=[
                        ft.Tab(label=TEXT["console"]),
                        self._problems_tab,
                        ft.Tab(label=TEXT["debug_tab"]),
                    ],
                    tab_alignment=ft.TabAlignment.START,
                    expand=True,
                ),
                self._copy,
                clear,
                self._toggle,
            ],
            spacing=0,
        )
        self.on_copy: Callable[[str], Awaitable[None]] | None = None
        # a click on a file and line of a traceback
        self.on_link: Callable[[Path, int], Awaitable[None]] | None = None
        self.limit: Callable[[], float] = lambda: 600  # the tallest it may get
        self.on_resized: Callable[[float], Awaitable[None]] | None = None
        self._height: float = _HEIGHT
        self._drag_from: float = 0  # panel height plus pointer y, constant while dragging
        self._border = ft.GestureDetector(
            content=ft.Container(height=5),
            mouse_cursor=ft.MouseCursor.RESIZE_ROW,
            drag_interval=16,
            on_vertical_drag_start=self._on_drag_start,
            on_vertical_drag_update=self._on_drag,
            on_vertical_drag_end=self._on_drag_end,
        )
        self._tabs = ft.Tabs(
            length=3,
            content=ft.Column([self._border, header, self._view], spacing=0),
            on_change=self._on_tab,
        )
        self.control = ft.Container(
            content=self._tabs,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
        )
        self._show(False)

    def _on_tab(self, e: ft.Event) -> None:
        self._show_buttons()
        self._update()

    def _show_buttons(self) -> None:
        self._clear.visible = self._copy.visible = self.tab == CONSOLE  # they are for the console

    @property
    def tab(self) -> int:
        return self._tabs.selected_index

    def show_tab(self, tab: int) -> None:
        """Open the panel on this tab."""
        self._tabs.selected_index = tab
        self._show_buttons()
        self._set_open(True)

    def show_problems(
        self, problems: list[Problem], root: Path, on_open: Callable[[Problem], Awaitable[None]]
    ) -> None:
        """Redraw the Problems tab: one row per problem; a click goes to it."""

        def row(problem: Problem) -> ft.Control:
            error = problem.severity == ERROR
            try:
                name = problem.path.relative_to(root).as_posix()
            except ValueError:  # not under the project
                name = str(problem.path)

            async def go(e: ft.Event | None) -> None:
                await on_open(problem)

            return ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.ERROR_OUTLINE if error else ft.Icons.WARNING_AMBER,
                            color=ft.Colors.ERROR if error else ft.Colors.SECONDARY,
                            size=16,
                        ),
                        ft.Text(problem.message, size=12, no_wrap=True),
                        ft.Text(
                            f"{name}:{problem.line + 1}",
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            no_wrap=True,
                        ),
                    ],
                    spacing=8,
                ),
                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                on_click=go,
            )

        if problems:
            self._problems.controls = [row(p) for p in problems[:_MAX_PROBLEMS]]
            if len(problems) > _MAX_PROBLEMS:
                more = TEXT["more_problems"].format(count=len(problems) - _MAX_PROBLEMS)
                self._problems.controls.append(ft.Container(ft.Text(more, size=12), padding=8))
            self._problems_tab.label = TEXT["problems_count"].format(count=len(problems))
        else:
            empty = ft.Text(TEXT["no_problems"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            self._problems.controls = [ft.Container(empty, padding=8)]
            self._problems_tab.label = TEXT["problems"]
        self._update(self._problems)
        self._update(self._problems_tab)

    def _show(self, open_: bool) -> None:
        self._open = open_
        self._view.visible = self._border.visible = open_
        self.control.height = self._height if open_ else None
        self._toggle.icon = ft.Icons.EXPAND_MORE if open_ else ft.Icons.EXPAND_LESS
        self._toggle.tooltip = TEXT["collapse"] if open_ else TEXT["expand"]

    def _set_open(self, open_: bool) -> None:
        self._show(open_)
        self._update()

    def _update(self, control: ft.Control | None = None) -> None:
        try:
            (control or self.control).update()
        except RuntimeError:  # not on a page yet
            pass

    def set_height(self, height: float) -> None:
        """The height while open, kept within the limits."""
        self._height = max(_MIN_HEIGHT, min(height, self.limit()))
        if self._open:
            self.control.height = self._height
            self._update()

    def _on_drag_start(self, e: ft.DragStartEvent) -> None:
        self._drag_from = self._height + e.global_position.y

    def _on_drag(self, e: ft.DragUpdateEvent) -> None:
        # Not the deltas: Flet drops the updates that come within drag_interval.
        self.set_height(self._drag_from - e.global_position.y)

    async def _on_drag_end(self, e: ft.DragEndEvent) -> None:
        if self.on_resized is not None:
            await self.on_resized(self._height)

    def expand(self) -> None:
        if not self._open:
            self._set_open(True)

    def write(self, kind: str, text: str = "") -> None:
        """Queue a line ("out", "err", "warn", "ok" or "info").

        "exit" calls on_exit_flushed, after the lines before it."""
        self._queue.put((kind, text))

    def clear(self) -> None:
        self._blocks.clear()
        self._total = 0
        self._console.controls.clear()
        self._console.update()

    async def copy_all(self) -> None:
        """Copy every line, also the ones the list has not drawn, which a selection misses."""
        lines = [split_styles(line)[0] for _, lines in self._blocks for line in lines]
        if lines and self.on_copy is not None:
            await self.on_copy("\n".join(lines))

    def lines_from_last(self) -> Iterator[str]:
        for _, lines in reversed(self._blocks):
            yield from (split_styles(line)[0] for line in reversed(lines))

    def _fill(self, control: ft.Text, text: str) -> None:
        """Put the text in a block, with its colours and its tracebacks' places as links."""
        # a colour ends with its line, whatever line comes next
        text, styles = split_styles(text.replace("\n", "\x1b[0m\n") if "\x1b" in text else text)
        parts = split_links(text)
        if len(parts) == 1 and parts[0][1] is None and not any(s[1] or s[2] for s in styles):
            control.value, control.spans = text, []
            return

        def span(piece: str, link: Link | None, colour: str | None, bold: bool) -> ft.TextSpan:
            style = None
            if link or colour or bold:
                style = ft.TextStyle(
                    color=_COLOURS.get(colour),
                    weight=ft.FontWeight.BOLD if bold else None,
                    decoration=ft.TextDecoration.UNDERLINE if link else None,
                )
            if link is None:
                return ft.TextSpan(piece, style=style)

            async def go(e: ft.Event | None) -> None:
                if self.on_link is not None:
                    await self.on_link(*link)

            return ft.TextSpan(piece, style=style, on_click=go)

        # The links and the colours cut the same text at different places.
        spans = []
        left, colour, bold = 0, None, False  # what is left of the current style's text
        rest = iter(styles)
        for piece, link in parts:
            while piece:
                if not left:
                    styled, colour, bold = next(rest)
                    left = len(styled)
                size = min(left, len(piece))
                spans.append(span(piece[:size], link, colour, bold))
                piece, left = piece[size:], left - size
        control.value, control.spans = "", spans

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
                self._fill(controls[-1 - back], "\n".join(blocks[-1 - back][1]))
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
