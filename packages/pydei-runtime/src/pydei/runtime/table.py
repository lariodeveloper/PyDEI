"""The Table on screen: a header that stays, over a list of rows that scrolls. In ft.DataTable the
header scrolls away with the rows."""

import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import flet as ft

from .updates import is_enabled, request_update

_ROW = 36
_HEADER = 40
_DOUBLE_CLICK = 0.4  # seconds

focused: "TableView | None" = None  # what the keys go to


@dataclass
class _RowEvent:
    data: int


@ft.control("ListView", isolated=True)
class _Rows(ft.ListView):
    """Flet compares these controls, which can be thousands, only when the list itself updates."""


@ft.control
class TableView(ft.Container):
    """`keys` takes the focus for the whole table: a field that is not seen."""

    def init(self) -> None:
        self.columns: Sequence[Mapping[str, object]] = ()
        self.rows: tuple[tuple[object, ...], ...] = ()
        self.selected: int | None = None
        self.on_select = self.on_open = None
        self._clicked: tuple[int | None, float] = (None, 0.0)
        self._offset = self._viewport = 0.0
        self.keys = ft.TextField(
            read_only=True,
            show_cursor=False,
            width=1,
            height=1,
            opacity=0,
            border=ft.NoInputBorder(),
            on_focus=lambda e: self._focus(True),
            on_blur=lambda e: self._focus(False),
        )
        self.header = ft.Container(height=_HEADER, bgcolor=ft.Colors.SURFACE_CONTAINER)
        self.list = _Rows(
            expand=True,
            item_extent=_ROW,
            on_scroll=self._on_scroll,
            on_size_change=self._on_size,
        )
        self.content = ft.Column([ft.Stack([self.header, self.keys]), self.list], spacing=0)
        self.clip_behavior = ft.ClipBehavior.ANTI_ALIAS
        self._outline(ft.Colors.OUTLINE_VARIANT)

    def _outline(self, color: str) -> None:
        self.border = ft.Border.all(1, color)

    def _focus(self, has_it: bool) -> None:
        global focused
        if has_it:
            focused = self
        elif focused is self:
            focused = None
        self._outline(ft.Colors.PRIMARY if has_it else ft.Colors.OUTLINE_VARIANT)
        request_update(self)

    def _cells(self, values: Sequence[object], bold: bool = False) -> ft.Row:
        cells = []
        for i, column in enumerate(self.columns):
            value = values[i] if i < len(values) else None
            width, align = column.get("width"), column.get("align")
            cells.append(
                ft.Text(
                    "" if value is None else str(value),
                    width=width,
                    expand=None if width else True,
                    text_align=ft.TextAlign[align.upper()] if align else None,
                    weight=ft.FontWeight.W_600 if bold else None,
                    no_wrap=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            )
        return ft.Row(cells, spacing=16)

    def _line(self, index: int) -> ft.Control:
        async def on_tap(e: object) -> None:
            await self._click(index)

        padding = ft.Padding.symmetric(horizontal=12)
        return ft.Container(self._cells(self.rows[index]), padding=padding, on_click=on_tap)

    def set_columns(self, columns: Sequence[Mapping[str, object]]) -> None:
        self.columns = columns
        self.header.content = self._cells([column["title"] for column in columns], bold=True)
        self.header.padding = ft.Padding.symmetric(horizontal=12)
        rows, self.rows, self.list.controls = self.rows, (), []
        self.set_rows(rows)

    def set_rows(self, rows: tuple[tuple[object, ...], ...]) -> None:
        """A row that is the same keeps its controls: drawing a long table takes seconds."""
        before, lines, chosen = self.rows, self.list.controls, self.selected
        self.select(None)
        self.rows = rows
        self.list.controls = [
            lines[i] if i < len(before) and before[i] == row else self._line(i)
            for i, row in enumerate(rows)
        ]
        self._offset = min(self._offset, max(len(rows) * _ROW - self._viewport, 0))
        if chosen is not None and chosen < len(rows):
            self.select(chosen)

    def select(self, index: int | None) -> None:
        """Show the row as selected. It calls no event."""
        for i, color in ((self.selected, None), (index, ft.Colors.SECONDARY_CONTAINER)):
            if i is not None:
                self.list.controls[i].bgcolor = color
                request_update(self.list.controls[i])
        self.selected = index

    def set_viewport(self, height: float) -> None:
        self._viewport = height

    async def _on_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self.set_viewport(e.height)
        await self.show_selected()

    def _on_scroll(self, e: ft.OnScrollEvent) -> None:
        self._offset = e.pixels

    async def show_selected(self) -> None:
        """Scroll to the selected row, if it is not in sight."""
        if self.selected is None or not self._viewport:
            return
        top = self.selected * _ROW
        offset = min(max(self._offset, top + _ROW - self._viewport), top)
        if offset != self._offset:
            self._offset = offset
            await self.list.scroll_to(offset=offset, duration=0)

    async def _choose(self, index: int) -> None:
        """The user goes to a row."""
        if index != self.selected:
            self.select(index)
            await self.show_selected()
            if self.on_select is not None:
                await self.on_select(_RowEvent(index))

    async def _click(self, index: int) -> None:
        if not is_enabled(self):
            return
        now = time.monotonic()
        row, at = self._clicked
        second = row == index and now - at <= _DOUBLE_CLICK
        self._clicked = (None, 0.0) if second else (index, now)
        await self.keys.focus()
        await self._choose(index)
        if second and self.on_open is not None:
            await self.on_open(_RowEvent(index))

    async def press(self, key: str) -> bool:
        """A key, while the table has the focus. False: the table does nothing with it."""
        if key == "Enter":
            if self.on_open is None or self.selected is None:
                return False
            await self.on_open(_RowEvent(self.selected))
            return True
        count = len(self.rows)
        page = max(int(self._viewport // _ROW) - 1, 1)
        steps = {"Arrow Down": 1, "Arrow Up": -1, "Page Down": page, "Page Up": -page}
        steps |= {"Home": -count, "End": count}
        if key not in steps:
            return False
        if count:
            at = -1 if self.selected is None else self.selected
            await self._choose(min(max(at + steps[key], 0), count - 1))
        return True
