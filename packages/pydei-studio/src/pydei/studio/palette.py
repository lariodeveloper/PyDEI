"""Component library of the designer (spec 2026-12-24-component-library): cards to drag."""

from collections.abc import Callable

import flet as ft

from pydei.core import REGISTRY

from .design_area import GROUP, feedback
from .state import StudioState
from .strings import TEXT

_COLUMNS = 2  # cards per line
_GAP = 6

_ICONS = {
    "Form": ft.Icons.WEB_ASSET,
    "Column": ft.Icons.TABLE_ROWS_OUTLINED,  # its children are stacked
    "Row": ft.Icons.VIEW_COLUMN_OUTLINED,
    "Label": ft.Icons.TITLE,
    "Button": ft.Icons.CROP_7_5,
    "TextField": ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
}


def component_icon(type_name: str) -> ft.Icons:
    return _ICONS.get(type_name, ft.Icons.WIDGETS_OUTLINED)


def _card(type_name: str) -> ft.Control:
    box = ft.Container(
        ft.Row(
            [
                ft.Icon(component_icon(type_name), size=16, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(type_name, size=12, no_wrap=True),
            ],
            spacing=6,
        ),
        height=28,
        padding=ft.Padding.symmetric(horizontal=8),
        border_radius=4,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
    )

    def on_hover(e: ft.Event) -> None:
        box.bgcolor = (
            ft.Colors.SURFACE_CONTAINER_HIGHEST if e.data else ft.Colors.SURFACE_CONTAINER_LOW
        )
        box.update()

    box.on_hover = on_hover
    drag = ft.Draggable(
        group=GROUP,
        data=f"new:{type_name}",
        content=box,
        content_feedback=feedback(type_name),
    )
    return ft.Container(drag, expand=True)  # a Draggable ignores `expand`


def section_header(title: str, opened: bool, on_click) -> ft.Control:
    """The title of a collapsible group, with its arrow."""
    muted = ft.Colors.ON_SURFACE_VARIANT
    arrow = ft.Icons.EXPAND_MORE if opened else ft.Icons.CHEVRON_RIGHT
    return ft.Container(
        ft.Row(
            [ft.Icon(arrow, size=16, color=muted), ft.Text(title, size=12, color=muted)],
            spacing=4,
        ),
        height=24,
        border_radius=4,
        on_click=on_click,
    )


class SearchBox:
    """A search field that Esc clears, and where Delete edits the text, not the form."""

    def __init__(self, state: StudioState, hint: str, on_change: Callable[[], None]) -> None:
        self._state = state
        self._on_change = on_change
        self._focused = False
        self.field = ft.TextField(
            hint_text=hint,
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            text_size=13,
            on_change=lambda e: on_change(),
            on_focus=lambda e: self._focus(True),
            on_blur=lambda e: self._focus(False),
        )

    @property
    def text(self) -> str:
        return (self.field.value or "").strip().lower()

    def _focus(self, focused: bool) -> None:
        self._focused = self._state.typing = focused

    def clear(self) -> None:
        """Esc: only while the field has the focus."""
        if self._focused:
            self.field.value = ""
            self._on_change()


class Palette:
    """One draggable card per registered component, grouped by category."""

    def __init__(self, state: StudioState) -> None:
        self.state = state
        self.shown: list[str] = []  # the component types on screen, in order
        self._collapsed: set[str] = set()
        self._box = SearchBox(state, TEXT["search_components"], self._refresh)
        self.search = self._box.field
        self._list = ft.ListView(expand=True, spacing=_GAP)
        self.control = ft.Column([self.search, self._list], expand=True, spacing=_GAP)
        self._refresh()

    def clear_search(self) -> None:
        self._box.clear()

    def toggle(self, category: str) -> None:
        self._collapsed ^= {category}
        self._refresh()

    def _refresh(self) -> None:
        text = self._box.text
        categories: dict[str, list[str]] = {}
        for spec in REGISTRY.values():
            if spec.type != "Form" and (text in spec.type.lower() or text in spec.category.lower()):
                categories.setdefault(spec.category, []).append(spec.type)
        self.shown = []
        lines: list[ft.Control] = []
        for category, types in categories.items():
            opened = bool(text) or category not in self._collapsed
            on_click = None if text else lambda e, name=category: self.toggle(name)
            lines.append(section_header(category, opened, on_click))
            if not opened:
                continue
            self.shown += types
            for i in range(0, len(types), _COLUMNS):
                cards = [_card(t) for t in types[i : i + _COLUMNS]]
                blanks = [ft.Container(expand=True) for _ in range(_COLUMNS - len(cards))]
                lines.append(ft.Row([*cards, *blanks], spacing=_GAP))
        if not categories:
            lines.append(
                ft.Text(TEXT["no_components"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            )
        self._list.controls = lines
        try:
            self.control.update()
        except RuntimeError:  # not on the page yet
            pass
