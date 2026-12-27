"""Component library of the designer (spec 2026-12-24-component-library): cards to drag."""

from collections.abc import Callable
from time import monotonic

import flet as ft

from pydei.core import REGISTRY, ROOTS

from .clicks import DoubleClick
from .design_area import draggable, feedback
from .state import StudioState
from .strings import TEXT

# These are added from the menu of what they are in.
PARTS = ("Tab", "Menu", "MenuItem", "Separator")
_COLUMNS = 2  # cards per line
_GAP = 6
_KEY_SECONDS = 0.3  # from Enter in a card to its click event

_ICONS = {
    "Form": ft.Icons.WEB_ASSET,
    "Dialog": ft.Icons.PICTURE_IN_PICTURE_OUTLINED,
    "Column": ft.Icons.TABLE_ROWS_OUTLINED,  # its children are stacked
    "Row": ft.Icons.VIEW_COLUMN_OUTLINED,
    "Grid": ft.Icons.GRID_VIEW,
    "Stack": ft.Icons.LAYERS_OUTLINED,
    "FormView": ft.Icons.FEATURED_PLAY_LIST_OUTLINED,
    "TabView": ft.Icons.TAB,
    "Tab": ft.Icons.TAB_UNSELECTED,
    "Label": ft.Icons.TITLE,
    "Button": ft.Icons.CROP_7_5,
    "TextField": ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
    "TextArea": ft.Icons.NOTES,
    "CheckBox": ft.Icons.CHECK_BOX_OUTLINED,
    "Select": ft.Icons.ARROW_DROP_DOWN_CIRCLE_OUTLINED,
    "RadioGroup": ft.Icons.RADIO_BUTTON_CHECKED,
    "DatePicker": ft.Icons.CALENDAR_MONTH_OUTLINED,
    "NumberField": ft.Icons.PIN_OUTLINED,
    "Image": ft.Icons.IMAGE_OUTLINED,
    "Table": ft.Icons.TABLE_CHART_OUTLINED,
    "Chart": ft.Icons.BAR_CHART,
    "ProgressBar": ft.Icons.LINEAR_SCALE,
    "MenuBar": ft.Icons.MENU,
    "ToolBar": ft.Icons.CONSTRUCTION,
    "StatusBar": ft.Icons.CALL_TO_ACTION_OUTLINED,
    "ContextMenu": ft.Icons.MOUSE_OUTLINED,
    "Menu": ft.Icons.MENU_OPEN,
    "MenuItem": ft.Icons.SMART_BUTTON,
    "Separator": ft.Icons.HORIZONTAL_RULE,
}


def component_icon(type_name: str) -> ft.Icons:
    return _ICONS.get(type_name, ft.Icons.WIDGETS_OUTLINED)


def _card(type_name: str, on_click: Callable[[str], None]) -> ft.Control:
    box = ft.Container(
        ft.Row(
            [
                ft.Icon(component_icon(type_name), size=16, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(type_name, size=12, no_wrap=True),
            ],
            spacing=4,
        ),
        height=28,
        padding=ft.Padding.symmetric(horizontal=4),
        border_radius=4,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        ink=True,  # it can have the focus
        on_click=lambda e: on_click(type_name),
    )

    def on_hover(e: ft.Event) -> None:
        box.bgcolor = (
            ft.Colors.SURFACE_CONTAINER_HIGHEST if e.data else ft.Colors.SURFACE_CONTAINER_LOW
        )
        box.update()

    box.on_hover = on_hover
    detector = ft.GestureDetector(content=box)
    drag = draggable(f"new:{type_name}", detector, feedback(type_name))
    # Read together with the text of the card: "Add, Button".
    return ft.Semantics(content=drag, label=TEXT["add"], button=True, expand=True)


def section_header(title: str, opened: bool, on_click) -> ft.Control:
    """The title of a collapsible group, with its arrow."""
    muted = ft.Colors.ON_SURFACE_VARIANT
    arrow = ft.Icons.EXPAND_MORE if opened else ft.Icons.CHEVRON_RIGHT
    return ft.Container(
        ft.Row(
            [ft.Icon(arrow, size=16, color=muted), ft.Text(title, size=12, color=muted)],
            spacing=4,
        ),
        key=title,  # so it keeps the focus when the list is made again
        height=24,
        border_radius=4,
        ink=on_click is not None,  # it can have the focus
        on_click=on_click,
    )


class SearchBox:
    """A search field that Esc clears, and where Delete edits the text, not the form."""

    def __init__(
        self,
        state: StudioState,
        hint: str,
        on_change: Callable[[], None],
        on_enter: Callable[[], None] | None = None,
    ) -> None:
        self._state = state
        self._on_change = on_change
        self.focused = False
        self.field = ft.TextField(
            hint_text=hint,
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            text_size=13,
            on_change=lambda e: on_change(),
            on_focus=lambda e: self._focus(True),
            on_blur=lambda e: self._focus(False),
            on_submit=lambda e: on_enter() if on_enter else None,
        )

    @property
    def text(self) -> str:
        return (self.field.value or "").strip().lower()

    def _focus(self, focused: bool) -> None:
        self.focused = self._state.typing = focused

    def clear(self) -> None:
        """Esc: only while the field has the focus."""
        if self.focused:
            self.field.value = ""
            self._on_change()


class Palette:
    """One draggable card per registered component, grouped by category. A double click, or Enter,
    adds the component next to the selected one."""

    def __init__(self, state: StudioState) -> None:
        self.state = state
        self.shown: list[str] = []  # the component types on screen, in order
        self._collapsed: set[str] = set()
        self._box = SearchBox(state, TEXT["search_components"], self._refresh, self._add_first)
        self._clicks = DoubleClick()
        self._key_at = -1.0
        self.search = self._box.field
        self._list = ft.ListView(expand=True, spacing=_GAP)
        self.control = ft.Column([self.search, self._list], expand=True, spacing=_GAP)
        self._refresh()

    def clear_search(self) -> None:
        self._box.clear()

    @property
    def searching(self) -> bool:
        return self._box.focused

    def key_pressed(self) -> None:
        """Enter or space, anywhere: Flet sends a card's click right after it."""
        self._key_at = monotonic()

    def _click(self, type_name: str) -> None:
        by_key = monotonic() - self._key_at < _KEY_SECONDS
        if by_key or self._clicks.again(type_name):
            self._key_at = -1.0
            self.state.add(type_name)

    async def _add_first(self) -> None:
        """Enter in the search: add the first result."""
        if self._box.text and self.shown:
            self.state.add(self.shown[0])
        await self.search.focus()  # Enter takes it out of a text field

    def toggle(self, category: str) -> None:
        self._collapsed ^= {category}
        self._refresh()

    def _refresh(self) -> None:
        text = self._box.text
        categories: dict[str, list[str]] = {}
        for spec in REGISTRY.values():
            if spec.type in (*ROOTS, *PARTS):
                continue
            if text in spec.type.lower() or text in spec.category.lower():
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
                cards = [_card(t, self._click) for t in types[i : i + _COLUMNS]]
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
