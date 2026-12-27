"""The window where the user searches the options of a Select."""

import unicodedata
from collections.abc import Callable, Mapping

import flet as ft

from . import dates
from .updates import request_update

_ROW = 40
_ROWS = 8  # in sight, if they fit
_REST = 330  # the height of what is around the list
_MOST = 100
_ENGLISH = {
    "search": "Search",
    "clear": "Clear",
    "cancel": "Cancel",
    "none": "Nothing found",
    "more": f"The first {_MOST}. Write more to find the others.",
}
_PORTUGUESE = {
    "search": "Buscar",
    "clear": "Limpar",
    "cancel": "Cancelar",
    "none": "Nenhum resultado",
    "more": f"Os {_MOST} primeiros. Escreva mais para achar os outros.",
}


def _plain(text: str) -> str:
    """Without accents or capitals."""
    letters = unicodedata.normalize("NFD", text)
    return "".join(c for c in letters if not unicodedata.combining(c)).casefold()


def found(options: Mapping[object, str], wanted: str) -> list[object]:
    """The values whose text has `wanted`: first the ones that start with it."""
    wanted = _plain(wanted.strip())
    texts = [(value, _plain(text)) for value, text in options.items()]
    values = [(not text.startswith(wanted), value) for value, text in texts if wanted in text]
    return [value for _, value in sorted(values, key=lambda pair: pair[0])]


class SearchWindow:
    """`choose(value)` is called with the value chosen, or None to clear it; `cancel()` if the
    user gives up. `height` is the one of the app's window."""

    def __init__(
        self,
        options: Mapping[object, str],
        current: object,
        choose: Callable[[object], None],
        cancel: Callable[[], None],
        height: float,
    ) -> None:
        self._rows = min(max(int(height - _REST) // _ROW, 3), _ROWS)
        words = _PORTUGUESE if dates.region().language.startswith("pt") else _ENGLISH
        self._options, self._current, self._words = options, current, words
        self._choose = choose
        self.at = 0  # the line that Enter chooses
        self.field = ft.TextField(
            hint_text=words["search"],
            prefix_icon=ft.Icons.SEARCH,
            autofocus=True,
            expand=True,
            on_change=lambda e: self._search(),
            on_submit=lambda e: self._submit(),
        )
        self.list = ft.ListView(height=_ROW * self._rows, item_extent=_ROW)
        self.note = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.buttons = ft.Row(
            [
                ft.Button(words["clear"], on_click=lambda e: choose(None)),
                ft.Button(words["cancel"], on_click=lambda e: cancel()),
            ],
            alignment=ft.MainAxisAlignment.END,
        )
        self._search()

    def _line(self, value: object) -> ft.Container:
        text = ft.Text(self._options[value], no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
        return ft.Container(
            text,
            data=value,
            padding=ft.Padding.symmetric(horizontal=12),
            alignment=ft.Alignment.CENTER_LEFT,
            border_radius=4,
            ink=True,
            on_click=lambda e: self._choose(value),
        )

    def _search(self) -> None:
        values = found(self._options, self.field.value or "")
        self.note.value = "" if values else self._words["none"]
        if len(values) > _MOST:
            values, self.note.value = values[:_MOST], self._words["more"]
        self.list.controls = [self._line(value) for value in values]
        self.at = values.index(self._current) if self._current in values else 0
        self._mark(True)
        request_update(self.list)
        request_update(self.note)

    def _mark(self, on: bool) -> None:
        if self.list.controls:
            line = self.list.controls[self.at]
            line.bgcolor = ft.Colors.SECONDARY_CONTAINER if on else None
            request_update(line)

    def _submit(self) -> None:
        if self.list.controls:
            self._choose(self.list.controls[self.at].data)

    async def show_marked(self) -> None:
        if self.list.controls:
            await self.list.scroll_to(offset=max(self.at - self._rows // 2, 0) * _ROW, duration=0)

    async def press(self, key: str) -> bool:
        """A key, while the window is open. False: the window does nothing with it."""
        if key == "Enter":  # the text field does it, and no button of the form should
            return True
        steps = {"Arrow Down": 1, "Arrow Up": -1, "Page Down": self._rows, "Page Up": -self._rows}
        if key not in steps:
            return False
        self._mark(False)
        self.at = min(max(self.at + steps[key], 0), max(len(self.list.controls) - 1, 0))
        self._mark(True)
        await self.show_marked()
        return True
