"""The DatePicker on screen: a field to type the date, with a button that opens the calendar."""

from datetime import date

import flet as ft

from .dates import calendar, chosen_date, date_text, parse_date, region
from .typed_field import TypedField

open_calendar: ft.DatePicker | None = None  # the Esc is for it


@ft.control
class DateField(TypedField):
    def init(self) -> None:
        super().init()
        self.suffix_icon = ft.IconButton(
            ft.Icons.CALENDAR_MONTH, tooltip=region().calendar, on_click=self._open_calendar
        )

    def _read(self, text: str) -> date | None:
        return parse_date(text)

    def _write(self, value: date) -> str:
        return date_text(value)

    def _example(self) -> str:
        return region().hint

    async def _open_calendar(self, e: object) -> None:
        global open_calendar
        picker = calendar(self.typed, self.low, self.high)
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
