"""The Select on screen: a field with a menu or, with `search`, with a window to search."""

from collections.abc import Hashable, Mapping

import flet as ft

from . import table
from .updates import is_enabled, request_update

open_menu: ft.Control | None = None  # the Select with its menu open: the Esc is for it


def has_option(options: Mapping[object, str], value: object) -> bool:
    return isinstance(value, Hashable) and value in options


def option_keys(options: Mapping[object, str]) -> dict[str, object]:
    """The value of each key. The key is the number of the option, after a character no text has:
    1 and "1" can both be there."""
    return {v if isinstance(v, str) else f"\ue000{i}": v for i, v in enumerate(options)}


@ft.control
class SelectField(ft.DropdownM2):
    """Not ft.Dropdown: that one shows no focus and only fills the width with `expand`. Flutter
    takes the focus out of it after a click, and gives it back when the menu closes."""

    def init(self) -> None:
        self._by_key: dict[str, object] = {}  # of each key, which Flet wants as a text
        clicked = False

        def on_click(e: object) -> None:
            nonlocal clicked
            clicked = True

        def on_blur(e: object) -> bool:  # opening and closing the menu is not leaving the field
            nonlocal clicked
            global open_menu
            opens, clicked = clicked, False
            if opens:
                open_menu = self
            return not opens

        def on_focus(e: object) -> bool:
            global open_menu
            closes, open_menu = open_menu is self, None
            return not closes

        self.on_click, self.on_blur, self.on_focus = on_click, on_blur, on_focus

    @property
    def choice(self) -> object:
        return self._by_key.get(self.value)

    @property
    def text(self) -> str:
        return next((o.text or o.key for o in self.options if o.key == self.value), "")

    def set_options(self, options: Mapping[object, str]) -> None:
        choice = self.choice
        self._by_key = option_keys(options)
        self.options = [
            ft.dropdownm2.Option(key, text)
            for key, text in zip(self._by_key, options.values(), strict=True)
        ]
        self.set_choice(choice)

    def set_choice(self, value: object) -> None:
        """None if it is not one of the options, as can happen in the file."""
        self.value = next((k for k, v in self._by_key.items() if v == value), None)


@ft.control
class SearchField(ft.TextField):
    def init(self) -> None:
        self._options: Mapping[object, str] = {}
        self.choice: object = None
        self._searching = self._returning = False
        self.read_only, self.show_cursor = True, False
        self.suffix_icon = ft.Icon(ft.Icons.SEARCH, color=ft.Colors.ON_SURFACE_VARIANT)
        self.on_click, self.on_blur, self.on_focus = self._search, self._on_blur, self._on_focus

    @property
    def text(self) -> str:
        return self.value or ""

    def set_options(self, options: Mapping[object, str]) -> None:
        self._options = options
        self.set_choice(self.choice)

    def set_choice(self, value: object) -> None:
        self.choice = value if has_option(self._options, value) else None
        self.value = "" if self.choice is None else self._options[self.choice]

    def _on_focus(self, e: object) -> bool:
        table.focused = self
        returns, self._returning = self._returning, False
        return not returns

    def _on_blur(self, e: object) -> bool:  # the window is not leaving the field
        if table.focused is self:
            table.focused = None
        return not self._searching

    def will_unmount(self) -> None:
        self._on_blur(None)  # Flet does not send it for what leaves the screen

    async def press(self, key: str) -> bool:
        if key not in ("Arrow Down", "Enter", " "):
            return False
        await self._search(None)
        return True

    async def _search(self, e: object) -> None:
        from .dialog import search  # it needs the components, which need this module

        if self._searching or not is_enabled(self):
            return
        self._searching = self._returning = True
        title = self.label or self.hint_text or ""
        try:
            found = await search(self.page, title, self._options, self.choice)
        finally:
            self._searching = False
        before = self.choice
        if found is not None:
            self.set_choice(found[0])
            request_update(self)
        await self.focus()
        if self.choice != before and self.on_change is not None:
            await self.on_change(None)
