"""The menus: the items of a MenuBar and of a ContextMenu, and the box the second one opens."""

import asyncio
from collections.abc import Awaitable, Callable

import flet as ft

from pydei.core import COLOR_ROLES

TYPES = ("MenuBar", "Menu", "MenuItem", "Separator", "ContextMenu")
BARS = ("MenuBar", "ToolBar")  # at the start of a form, they touch the borders of the window
_LINE = 36  # the height of an item
_RULE = 9  # and of a separator
_ICON = 18
_AROUND = 42  # what is beside the text of an item: the icon and the padding
_ARROW = 32  # and, in a submenu, its arrow
_LEAST, _MOST = 180, 480  # the width of the texts
_BOX_LEAST = 238  # in a ContextMenu: a dialog of Material has 280 at least
_MARGIN = 6  # above and under the items of a ContextMenu

opened: set[int] = set()  # the menus on screen: the Esc that closes one does nothing else


def icon(name: str, size: int | None = None) -> ft.Icon:
    """A name that Material does not have shows a question mark."""
    found = getattr(ft.Icons, name.upper(), ft.Icons.QUESTION_MARK)
    return ft.Icon(found, size=size)


@ft.control
class MenuBox(ft.AlertDialog):
    """A ContextMenu. The one of Flet has no submenus, so this is a dialog at the mouse."""

    def init(self) -> None:
        self.gone = asyncio.Event()
        self.gone.set()
        self.alignment = ft.Alignment.TOP_LEFT
        self.content_padding = ft.Padding.symmetric(vertical=_MARGIN)
        self.actions_padding = 0
        self.barrier_color = ft.Colors.TRANSPARENT
        self.bgcolor = ft.Colors.SURFACE_CONTAINER
        self.shape = ft.RoundedRectangleBorder(radius=4)
        self.on_dismiss = self._on_gone

    def _on_gone(self, e: object) -> None:
        opened.discard(id(self))
        self.gone.set()

    async def show(self, page: ft.Page, x: float, y: float) -> None:
        """Until it closes. It stays inside the window."""
        lines = [line for line in self.content.controls if line.visible]
        if not lines or not self.gone.is_set():
            return
        height = 2 * _MARGIN + sum(line.height for line in lines)
        width = self.content.width
        left = x if x + width <= page.width else max(x - width, 0)
        top = max(min(y, page.height - height), 0)
        self.inset_padding = ft.Padding.only(left=left, top=top)
        self.gone.clear()
        opened.add(id(self))
        page.show_dialog(self)
        await self.gone.wait()

    async def close(self) -> None:
        if not self.gone.is_set():
            self.open = False
            self.update()
            await self.gone.wait()

    def closes_first(self, click: Callable | None) -> Callable[[object], Awaitable[object]]:
        """The click of one of its items."""

        async def on_click(e: object) -> object:
            await self.close()
            return await click(e) if click is not None else True

        return on_click


async def _nothing(e: object) -> bool:
    """The click of an item with no method. True: go on to the one of the form, if it has it."""
    return True


def _text_of(line: ft.Control) -> ft.Text:
    return line.content.controls[0] if isinstance(line.content, ft.Row) else line.content


def build(type_name: str, children: list[ft.Control], parent: str | None) -> tuple[ft.Control, ...]:
    """The control and its box. `parent`: the type of what it is in."""
    if type_name == "MenuBar":
        style = ft.MenuStyle(
            alignment=ft.Alignment.TOP_LEFT,
            bgcolor=ft.Colors.TRANSPARENT,
            shape=ft.RoundedRectangleBorder(radius=0),
            elevation=0,
            padding=0,
        )
        # Flet refuses a MenuBar with nothing in sight.
        bar = ft.MenuBar([*children, ft.Container(width=0)], expand=True, style=style)
        return bar, ft.Container(ft.Row([bar]))
    if type_name == "Separator":
        line = ft.Divider(height=_RULE)
        if parent in ("ToolBar", "StatusBar"):
            line = ft.Container(width=1, height=24, bgcolor=ft.Colors.OUTLINE_VARIANT)
            line.margin = ft.Margin.symmetric(horizontal=4)
        return line, line
    if type_name == "ContextMenu":
        column = ft.Column(children, spacing=0, tight=True)
        column.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        _fit(column)
        box = MenuBox(content=column)
        return box, box
    style = ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=8))
    text = ft.Text(no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
    if type_name == "MenuItem":
        muted = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        line = ft.MenuItemButton(ft.Row([text, muted]), style=style)
        line.on_click = _nothing  # without one, Material shows it as disabled
    else:
        line = ft.SubmenuButton(text, controls=children, style=style)
        line._items = children
        line.on_open = lambda e: opened.add(id(line))
        line.on_close = lambda e: opened.discard(id(line))
        if parent == "ContextMenu":  # Material thinks that it is in a bar
            line.content = ft.Row([text, ft.Icon(ft.Icons.ARROW_RIGHT, size=_ICON)])
            line.menu_style = ft.MenuStyle(alignment=ft.Alignment.TOP_RIGHT)
        elif parent == "Menu":
            line.content = ft.Row([text])
        _fit(line)
    line.height = _LINE
    text.expand = isinstance(line.content, ft.Row) or None
    return line, line


def _fit(menu: ft.SubmenuButton | ft.Column) -> None:
    """The items of a menu have the same width, so that their shortcuts end together."""
    in_box = isinstance(menu, ft.Column)
    width = _BOX_LEAST if in_box else _LEAST
    items = menu.controls if in_box else menu._items
    lines = [line for line in items if not isinstance(line, ft.Divider)]
    for line in lines:
        line.data = menu  # to fit it again when a text changes
        # ponytail: about the width of a letter; Flet does not tell the one of a text.
        letters = sum(len(p.value) for p in line.content.controls if isinstance(p, ft.Text))
        width = min(max(width, 8 * letters + 32), _MOST)
    for line in lines:
        has_arrow = isinstance(line, ft.SubmenuButton) and not in_box
        line.content.width = width - _ARROW if has_arrow else width
    if in_box:
        menu.width = width + _AROUND


def apply(
    control: ft.Control, box: ft.Control, type_name: str, name: str, values: dict[str, object]
) -> ft.Control:
    """As `apply_prop`."""
    value = values[name]
    if name == "bgcolor":
        found = ft.Colors.SURFACE_CONTAINER
        if value is not None:
            found = ft.Colors[value.upper()] if value in COLOR_ROLES else value
        box.bgcolor = found
        return box
    if name in ("visible", "disabled"):
        setattr(box, name, value)
        if name == "disabled" and type_name in ("MenuBar", "Menu"):
            for menu in [control] if type_name == "Menu" else control.controls[:-1]:
                # Material disables only an empty one.
                menu.controls = [] if value or menu.disabled else menu._items
        return box
    if name in ("icon", "checked"):
        found = "check" if values.get("checked") else values["icon"]
        in_bar = isinstance(control.content, ft.Text)
        blank = None if in_bar else ft.Container(width=_ICON)
        control.leading = icon(found, _ICON) if found else blank
        return control
    part = _text_of(control) if name == "text" else control.content.controls[1]
    part.value = value
    if control.data is None:  # a menu of the bar, or not in its menu yet
        return control
    _fit(control.data)
    return control.data
