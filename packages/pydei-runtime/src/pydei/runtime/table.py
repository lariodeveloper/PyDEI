"""The Table on screen: a header that stays, over a list of rows that scrolls. In ft.DataTable the
header scrolls away with the rows."""

import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

import flet as ft

from . import dates, numbers
from .cells import cell_text, in_order
from .updates import flush, is_enabled, request_update

_ROW = 36
_HEADER = 40
_FOOTER = 36
_SPACING = 16
_PADDING = 12  # at the left and at the right of a row
_CHECK = 32  # with the padding at its left
_NARROWEST = 80  # a column with no width
_SCROLLBAR = 12
_DOUBLE_CLICK = 0.4  # seconds
_ENGLISH = ("of", "First page", "Previous page", "Next page", "Last page")
_PORTUGUESE = (
    "de",
    "Primeira p\u00e1gina",
    "P\u00e1gina anterior",
    "Pr\u00f3xima p\u00e1gina",
    "\u00daltima p\u00e1gina",
)

focused: "TableView | None" = None  # what the keys go to


def with_focus() -> "TableView | None":
    """`focused`, unless it is hidden: Flet sends no on_blur for that."""
    control = focused
    while isinstance(control, ft.BaseControl):
        if not getattr(control, "visible", True):
            return None
        control = control.parent
    return focused


@dataclass
class _RowEvent:
    data: object


@ft.control("ListView", isolated=True)
class _Rows(ft.ListView):
    """Flet compares these controls, which can be thousands, only when the list itself updates."""


def _shape(column: Mapping[str, object]) -> dict[str, object]:
    width = column.get("width")
    return {"width": width, "expand": None if width else True}


def _check_box(on_click: Callable[[object], Awaitable[None]]) -> ft.Container:
    """Lighter than a Checkbox, for thousands of rows."""
    return ft.Container(
        ft.Icon(ft.Icons.CHECK_BOX_OUTLINE_BLANK, size=20),
        width=_CHECK,
        height=_ROW,
        alignment=ft.Alignment.CENTER_RIGHT,
        on_click=on_click,
    )


def _tick(box: ft.Container, icon: ft.IconData) -> None:
    empty = icon == ft.Icons.CHECK_BOX_OUTLINE_BLANK
    box.content.icon = icon
    box.content.color = ft.Colors.ON_SURFACE_VARIANT if empty else ft.Colors.PRIMARY


@ft.control
class TableView(ft.Container):
    """`keys` takes the focus for the whole table: a field that is not seen. The rows keep the
    numbers they have in `rows`: `order` is how the user sees them, and `shown` is one page."""

    def init(self) -> None:
        self.columns: Sequence[Mapping[str, object]] = ()
        self.rows: tuple[tuple[object, ...], ...] = ()
        self.colors: Sequence[str | None] = ()  # of each row
        self.order: list[int] = []
        self.shown: list[int] = []
        self.sorted_by: tuple[int, bool] | None = None  # the column, and if it goes down
        self.page_size = self.page_number = 0
        self.multi_select = False
        self.checked: set[int] = set()
        self.selected: int | None = None
        self.on_select = self.on_open = self.on_check = None
        self._lines: dict[int, ft.Container] = {}  # the controls of the rows in `shown`
        self._clicked: tuple[int | None, float] = (None, 0.0)
        self._offset = self._viewport = self._width = 0.0
        self.keys = ft.TextField(
            read_only=True,
            show_cursor=False,
            width=1,
            height=1,
            left=0,
            top=0,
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
        self.sheet = ft.Column([self.header, self.list], spacing=0, expand=True)
        self.across = ft.Row(
            [self.sheet],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            on_size_change=self._on_width,
        )
        self.footer = self._make_footer()
        # The keys are out of what scrolls: the focus would bring them into sight.
        self.content = ft.Stack([ft.Column([self.across, self.footer], spacing=0), self.keys])
        self.clip_behavior = ft.ClipBehavior.ANTI_ALIAS
        self._outline(ft.Colors.OUTLINE_VARIANT)

    def _make_footer(self) -> ft.Row:
        self._of, *names = _PORTUGUESE if dates.region().language.startswith("pt") else _ENGLISH

        def button(icon: ft.IconData, name: str, page: Callable[[], int]) -> ft.IconButton:
            async def on_click(e: object) -> None:
                await self._turn(page())

            return ft.IconButton(
                icon, icon_size=18, width=32, height=32, padding=0, tooltip=name, on_click=on_click
            )

        icons = ft.Icons
        buttons = [
            button(icons.FIRST_PAGE, names[0], lambda: 0),
            button(icons.CHEVRON_LEFT, names[1], lambda: self.page_number - 1),
            button(icons.CHEVRON_RIGHT, names[2], lambda: self.page_number + 1),
            button(icons.LAST_PAGE, names[3], lambda: self._last_page),
        ]
        return ft.Row(
            [ft.Text(size=12), *buttons],
            height=_FOOTER,
            spacing=0,
            alignment=ft.MainAxisAlignment.END,
            visible=False,
        )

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

    def will_unmount(self) -> None:
        self._focus(False)  # Flet sends no on_blur for what leaves the screen

    # What it shows

    def _title(self, number: int, column: Mapping[str, object]) -> ft.Container:
        async def on_click(e: object) -> None:
            await self._sort(number)

        text = ft.Text(
            column["title"],
            weight=ft.FontWeight.W_600,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
            expand=True,
            expand_loose=True,
        )
        down = self.sorted_by == (number, True)
        arrow = ft.Icon(
            ft.Icons.ARROW_DOWNWARD if down else ft.Icons.ARROW_UPWARD,
            size=14,
            visible=self.sorted_by is not None and self.sorted_by[0] == number,
        )
        align = ft.MainAxisAlignment[(column.get("align") or "start").upper()]
        title = ft.Row([text, arrow], spacing=4, alignment=align)
        return ft.Container(title, height=_HEADER, on_click=on_click, **_shape(column))

    def _in_row(self, box: ft.Container | None, cells: list[ft.Control]) -> dict[str, object]:
        """The content of a row, and the padding around it."""
        padding = ft.Padding.only(left=0 if box else _PADDING, right=_PADDING)
        content = ft.Row([box, *cells] if box else cells, spacing=_SPACING)
        return {"content": content, "padding": padding}

    def _show_header(self) -> None:
        async def on_check(e: object) -> None:
            await self._check_page()

        cells = [self._title(i, column) for i, column in enumerate(self.columns)]
        box = _check_box(on_check) if self.multi_select else None
        for name, value in self._in_row(box, cells).items():
            setattr(self.header, name, value)
        self._tick_header()

    def _tick_header(self) -> None:
        """Of the rows in sight."""
        if self.multi_select:
            count = sum(i in self.checked for i in self.shown)
            icon = ft.Icons.INDETERMINATE_CHECK_BOX if count else ft.Icons.CHECK_BOX_OUTLINE_BLANK
            if count and count == len(self.shown):
                icon = ft.Icons.CHECK_BOX
            _tick(self.header.content.controls[0], icon)

    def _line(self, index: int) -> ft.Container:
        async def on_tap(e: object) -> None:
            await self._click(index)

        async def on_check(e: object) -> None:
            await self._check([index], index not in self.checked)

        row = self.rows[index]
        cells = []
        for i, column in enumerate(self.columns):
            align = column.get("align")
            cells.append(
                ft.Text(
                    cell_text(row[i] if i < len(row) else None, column),
                    text_align=ft.TextAlign[align.upper()] if align else None,
                    no_wrap=True,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    **_shape(column),
                )
            )
        box = _check_box(on_check) if self.multi_select else None
        return ft.Container(**self._in_row(box, cells), on_click=on_tap)

    def _dress(self, index: int) -> None:
        """What changes in a row that stays."""
        line = self._lines[index]
        line.bgcolor = ft.Colors.SECONDARY_CONTAINER if index == self.selected else None
        cells = line.content.controls
        if self.multi_select:
            box, *cells = cells
            on = index in self.checked
            _tick(box, ft.Icons.CHECK_BOX if on else ft.Icons.CHECK_BOX_OUTLINE_BLANK)
        for cell in cells:
            cell.color = self.colors[index]

    def _redress(self, *rows: int | None) -> None:
        for index in rows:
            if index in self._lines:
                self._dress(index)
                request_update(self._lines[index])

    @property
    def _last_page(self) -> int:
        return max(len(self.rows) - 1, 0) // self.page_size if self.page_size else 0

    def _show(self) -> None:
        """Put the rows of the page on screen."""
        self.page_number = min(self.page_number, self._last_page)
        start = self.page_number * self.page_size
        self.shown = self.order[start : start + self.page_size if self.page_size else None]
        self._lines = {i: self._lines.get(i) or self._line(i) for i in self.shown}
        for index in self.shown:
            self._dress(index)
        self.list.controls = [*self._lines.values()]
        self._offset = min(self._offset, max(len(self.shown) * _ROW - self._viewport, 0))
        self._tick_header()
        self._show_footer(start)
        request_update(self.list)
        request_update(self)

    def _show_footer(self, start: int) -> None:
        note, *buttons = self.footer.controls
        self.footer.visible = self.page_size > 0
        first, last, count = (
            numbers.number_text(Decimal(n), 0)
            for n in (start + 1, start + len(self.shown), len(self.rows))
        )
        note.value = f"{first}\u2013{last} {self._of} {count}" if self.rows else count
        for i, button in enumerate(buttons):
            button.disabled = self.page_number == (0 if i < 2 else self._last_page)

    def _fit(self) -> None:
        """When the columns pass the width of the table, they scroll with the header."""
        gaps = _SPACING * (len(self.columns) - 1) + 2 * _PADDING
        needed = gaps + sum(column.get("width") or _NARROWEST for column in self.columns)
        if self.multi_select:
            needed += _CHECK + _SPACING - _PADDING
        scrolls = 0 < self._width < needed
        if scrolls != (self.across.scroll is not None):
            self._offset = 0  # Flutter makes the list again
        self.across.scroll = ft.ScrollMode.ALWAYS if scrolls else None
        self.sheet.expand = None if scrolls else True
        self.sheet.width = needed if scrolls else None
        self.sheet.margin = ft.Margin.only(bottom=_SCROLLBAR) if scrolls else None

    def _start_again(self) -> None:
        """Every row is different, but it has the same values."""
        self._lines = {}
        self._show_header()
        self._fit()
        self._show()

    def set_columns(self, columns: Sequence[Mapping[str, object]]) -> None:
        self.columns, self.sorted_by = columns, None
        self._arrange()
        self._start_again()

    def set_multi_select(self, on: bool) -> None:
        self.multi_select = on
        self.checked = set()
        self._start_again()

    def set_page_size(self, size: int) -> None:
        self.page_size, self.page_number = size, 0
        self._show()

    def set_rows(self, rows: tuple[tuple[object, ...], ...], colors: Sequence[str | None]) -> None:
        """A row that is the same keeps its controls: drawing a long table takes seconds."""
        same = {i for i in self._lines if i < len(rows) and self.rows[i] == rows[i]}
        self._lines = {i: line for i, line in self._lines.items() if i in same}
        self.rows, self.colors, self.checked = rows, colors, set()
        if self.selected is not None and self.selected >= len(rows):
            self.selected = None
        self._arrange()
        self._show()

    def set_colors(self, colors: Sequence[str | None]) -> None:
        self.colors = colors
        self._show()

    def set_checked(self, rows: set[int]) -> None:
        """It calls no event."""
        changed, self.checked = self.checked ^ rows, rows
        self._redress(*changed)
        self._tick_header()
        request_update(self.header)

    def select(self, index: int | None) -> None:
        """Show the row as selected, if it is in the page. It calls no event."""
        before, self.selected = self.selected, index
        self._redress(before, index)

    def _arrange(self) -> None:
        if self.sorted_by is None:
            self.order = [*range(len(self.rows))]
            return
        number, down = self.sorted_by
        values = [row[number] if number < len(row) else None for row in self.rows]
        self.order = in_order(values, self.columns[number], down)

    # What the user does

    def set_viewport(self, height: float) -> None:
        self._viewport = height

    async def _on_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self.set_viewport(e.height)
        offset, self._offset = self._offset, 0
        await self._scroll_to(offset)  # one that comes back to the screen is at the start
        await self.show_selected()

    def _on_width(self, e: ft.LayoutSizeChangeEvent) -> None:
        self._width = e.width
        before = self.across.scroll
        self._fit()
        if self.across.scroll != before:
            request_update(self.across)

    def _on_scroll(self, e: ft.OnScrollEvent) -> None:
        self._offset = e.pixels

    async def _scroll_to(self, offset: float) -> None:
        if offset != self._offset:
            self._offset = offset
            flush()  # the rows could be other ones
            await self.list.scroll_to(offset=offset, duration=0)

    async def _sort(self, number: int) -> None:
        if not is_enabled(self):
            return
        self.sorted_by = (number, self.sorted_by == (number, False))
        self._arrange()
        self._show_header()
        await self.keys.focus()
        await self._turn(0)

    async def _turn(self, page: int) -> None:
        if is_enabled(self):
            self.page_number = page
            self._show()
            await self._scroll_to(0)

    async def _check(self, rows: Sequence[int], on: bool) -> None:
        if not is_enabled(self):
            return
        await self.keys.focus()
        self.set_checked(self.checked | {*rows} if on else self.checked - {*rows})
        if self.on_check is not None:
            await self.on_check(_RowEvent(tuple(sorted(self.checked))))

    async def _check_page(self) -> None:
        await self._check(self.shown, not self.checked.issuperset(self.shown))

    def open_page_of(self, index: int) -> None:
        page = self.order.index(index) // self.page_size if self.page_size else 0
        if page != self.page_number:
            self.page_number = page
            self._show()

    async def show_selected(self) -> None:
        """Scroll to the selected row, if it is in the page but not in sight."""
        if self._viewport and self.selected in self._lines:
            top = self.shown.index(self.selected) * _ROW
            await self._scroll_to(min(max(self._offset, top + _ROW - self._viewport), top))

    async def _choose(self, index: int) -> None:
        """The user goes to a row."""
        changed = index != self.selected
        if changed:
            self.select(index)
        self.open_page_of(index)
        await self.show_selected()
        if changed and self.on_select is not None:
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

    async def point(self, y: float) -> None:
        """The right button at this height: the row under it is the selected one."""
        row = int((y - 1 - _HEADER + self._offset) // _ROW)
        inside = 0 <= y - 1 - _HEADER < self._viewport
        if inside and row < len(self.shown) and is_enabled(self):
            await self.keys.focus()
            await self._choose(self.shown[row])

    async def press(self, key: str) -> bool:
        """A key, while the table has the focus. False: the table does nothing with it."""
        if key == "Enter":
            if self.on_open is None or self.selected is None:
                return False
            await self.on_open(_RowEvent(self.selected))
            return True
        if key == " " and self.multi_select:
            if self.selected is not None:
                await self._check([self.selected], self.selected not in self.checked)
            return True
        count = len(self.rows)
        page = max(int(self._viewport // _ROW) - 1, 1)
        steps = {"Arrow Down": 1, "Arrow Up": -1, "Page Down": page, "Page Up": -page}
        steps |= {"Home": -count, "End": count}
        if key not in steps:
            return False
        if count:
            at = -1 if self.selected is None else self.order.index(self.selected)
            await self._choose(self.order[min(max(at + steps[key], 0), count - 1)])
        return True
