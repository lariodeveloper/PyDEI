"""The DatePicker on screen: a field to type the date, with a button that opens the calendar."""

from collections.abc import Awaitable, Callable
from datetime import date

import flet as ft

from .dates import calendar, chosen_date, date_text, parse_date, region
from .updates import request_update

open_calendar: ft.DatePicker | None = None  # the Esc is for it


@ft.control
class DateField(ft.TextField):
    """`value` is the text, and `day` the date in it."""

    def init(self) -> None:
        self.min_date: date | None = None
        self.max_date: date | None = None
        self.on_date: Callable[[object], Awaitable[object]] | None = None
        self.on_enter: Callable[[object], Awaitable[object]] | None = None
        self._last: date | None = None  # what the app knows of
        self.suffix_icon = ft.IconButton(
            ft.Icons.CALENDAR_MONTH, tooltip=region().calendar, on_click=self._open_calendar
        )
        self.on_blur, self.on_submit = self._on_blur, self._on_submit

    @property
    def day(self) -> date | None:
        """None too for a text that is not a date, or for one out of the limits."""
        found = parse_date(self.value or "")
        return None if found is None or self._limit(found) else found

    @property
    def valid(self) -> bool:
        return not (self.value or "").strip() or self.day is not None

    def _limit(self, value: date) -> str | None:
        """The limit that the date passes."""
        if self.min_date is not None and value < self.min_date:
            return f"\u2265 {date_text(self.min_date)}"
        if self.max_date is not None and value > self.max_date:
            return f"\u2264 {date_text(self.max_date)}"
        return None

    def set_date(self, value: date | None) -> None:
        self.value = "" if value is None else date_text(value)
        self.settle()

    def settle(self) -> bool:
        """Write the date in its format, or show what is wrong. Whether the date changed."""
        found = parse_date(self.value or "")
        limit = self._limit(found) if found else None
        self.error = None if self.valid else limit or region().hint
        if found is not None:
            self.value = date_text(found)
        changed, self._last = self.day != self._last, self.day
        return changed

    async def _settle(self) -> None:
        changed = self.settle()
        request_update(self)
        if changed and self.on_date is not None:
            await self.on_date(None)

    async def _on_blur(self, e: object) -> bool:
        await self._settle()
        return True

    async def _on_submit(self, e: object) -> None:
        await self._settle()
        if self.valid and self.on_enter is not None:
            await self.on_enter(e)

    async def _open_calendar(self, e: object) -> None:
        global open_calendar
        picker = calendar(self.day, self.min_date, self.max_date)
        if picker is None or open_calendar is not None:
            return

        def closed(e: object) -> None:
            global open_calendar
            open_calendar = None

        async def on_change(e: object) -> None:
            closed(e)
            self.value = date_text(chosen_date(picker))
            await self._settle()
            await self.focus()

        picker.on_change, picker.on_dismiss = on_change, closed
        open_calendar = picker
        self.page.show_dialog(picker)
