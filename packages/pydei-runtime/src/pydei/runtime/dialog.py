"""Forms shown as dialogs, ready-made messages, and the keys of the whole app: Enter, Esc and the
ones of a Table."""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from functools import partial

import flet as ft

from pydei.core import Node, shortcut_text

from . import date_field, menus, screens, select_field, table, updates
from .components import Button
from .form import Form
from .renderer import apply_prop, dialog_box, flet_color
from .search_window import SearchWindow

_MESSAGE_WIDTH = 480
_FUNCTION_KEYS = tuple(f"F{i}" for i in range(1, 13))

_page: ft.Page | None = None


def set_page(page: ft.Page | None) -> None:
    global _page
    _page = page


def app_page() -> ft.Page:
    if _page is None:
        raise RuntimeError(_NO_APP)
    return _page


class _Modal:
    """A box over the window, from `show` to its answer. `press` does the key of a role
    ("default" or "cancel") and says if something has it."""

    def __init__(self, box: ft.Container, press: Callable[[str], Awaitable[bool]]) -> None:
        self.press = press
        self._shown, self._gone = asyncio.Event(), asyncio.Event()
        self._answer: asyncio.Future[object] = asyncio.get_running_loop().create_future()
        box.on_size_change = lambda e: self._shown.set()
        self._alert = ft.AlertDialog(
            modal=True,
            content=box,
            content_padding=0,
            actions_padding=0,
            scrollable=box.height is None,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            on_dismiss=lambda e: self._gone.set(),
        )

    async def show(
        self, bgcolor: str | None = None, page: ft.Page | None = None, radius: int = 28
    ) -> object:
        self._alert.bgcolor = bgcolor
        self._alert.shape = ft.RoundedRectangleBorder(radius=radius)
        (page or _page).show_dialog(self._alert)
        _open.append(self)
        try:
            return await self._answer
        finally:
            _open.remove(self)

    @property
    def waiting(self) -> bool:
        return not self._answer.done()

    def answer(self, result: object) -> None:
        if self.waiting:
            self._answer.set_result(result)

    async def take_away(self) -> None:
        await self._shown.wait()  # Flet does not close one that is not on screen yet
        self._alert.open = False
        self._alert.update()

    async def gone(self) -> None:
        await self._gone.wait()


_open: list[_Modal] = []  # the last one is on top


def on_loop(call: Callable[..., Coroutine], *args: object) -> object:
    """Wait in a worker thread for what `call` returns."""
    loop = updates.app_loop()
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is not None:
        name = call.__name__
        raise RuntimeError(f"This would freeze the window: here, use: await ...{name}()")
    if loop is None:
        raise RuntimeError(_NO_APP)
    return asyncio.run_coroutine_threadsafe(call(*args), loop).result()


_NO_APP = "A dialog opens only while an app is running"


class Dialog(Form):
    """A form over the window. `show()` waits until it closes and returns its result."""

    _modal: _Modal | None = None
    _last: _Modal | None = None

    def show(self) -> object:
        """For `def` methods. The result is None when the user cancels."""
        return on_loop(self.show_async)

    async def show_async(self) -> object:
        """For `async def` methods: `result = await dialog.show_async()`."""
        page = app_page()
        if self._modal is not None:
            raise RuntimeError(f"{type(self).__name__} is already open")
        self.page = page
        self._modal = modal = _Modal(self.controls[0], partial(screens.press, self))
        try:
            if self._last is not None:  # the same controls cannot be in two boxes
                await self._last.gone()
            self._set_first_focus()
            screens.fill(self)
            self._opening = asyncio.create_task(screens.open_root(self))  # kept while it runs
            props = self._doc.form.props
            radius = props.get("border_radius", 28)
            result = await modal.show(flet_color(props.get("bgcolor")), radius=radius)
        finally:
            self._modal = None
            if self in screens.roots:
                screens.close_root(self)
        self._last = modal
        await modal.take_away()
        return result

    def close(self, result: object = None) -> None:
        """Close the dialog. `show()` returns `result`."""
        if self._modal is not None:
            updates.call_on_loop(self._modal.answer, result)

    def _build(self, node: Node, parent: Node | None = None) -> ft.Control:
        box = super()._build(node, parent)
        if node.type == "Button":
            button = self.components[node.name]
            method = button._control.on_click

            async def on_click(e: object) -> None:
                if method is not None and not await method(e):
                    return  # it failed: what the user typed is still there
                if button.result:
                    self.close(button.result)
                elif button.cancel and method is None:
                    self.close()

            button._control.on_click = on_click
        return box

    async def _press(self, role: str) -> bool:
        if await super()._press(role):
            return True
        if role == "cancel":
            self.close()
        return role == "cancel"

    def _stays(self) -> bool:
        return self._modal is not None and self._modal.waiting

    def _set_first_focus(self) -> None:
        """The first field, or the default button, unless a component has `autofocus`."""
        can = [c for c in self.components.values() if "autofocus" in c._values and c._usable()]
        if any(c.autofocus for c in can):
            return
        first = next((c for c in can if not isinstance(c, Button)), self._button("default"))
        if first is not None:
            values = first._values | {"autofocus": True}
            apply_prop(first._control, first._box, first.type, "autofocus", values)


async def _ask(text: str, title: str, buttons: dict[str, object]) -> object:
    """A message with these buttons, and what each one answers. Enter is the first one."""
    app_page()

    async def press(role: str) -> bool:
        if role == "cancel":
            modal.answer(None)
        return role == "cancel"

    def button(name: str, result: object) -> ft.Control:
        async def on_click(e: object) -> None:
            modal.answer(result)

        return ft.Button(name, on_click=on_click)

    row = [button(name, result) for name, result in buttons.items()]
    row[0].autofocus = True
    box = dialog_box(title, [ft.Text(text), ft.Row(row, alignment=ft.MainAxisAlignment.END)])
    box.max_width = _MESSAGE_WIDTH
    modal = _Modal(box, press)
    result = await modal.show()
    await modal.take_away()
    return result


async def search(
    page: ft.Page, title: str, options: Mapping[object, str], current: object
) -> tuple[object] | None:
    """What the user chose in a window with these options; (None,) for no option, and None if
    the user gave up."""

    async def press(role: str) -> bool:
        if role == "cancel":
            modal.answer(None)
        return role == "cancel"

    def choose(value: object) -> None:
        modal.answer((value,))

    window = SearchWindow(options, current, choose, lambda: modal.answer(None), page.height or 0)
    box = dialog_box(title, [ft.Row([window.field]), window.list, window.note, window.buttons])
    box.width = _MESSAGE_WIDTH
    modal = _Modal(box, press)
    table.focused = window
    try:
        return await modal.show(page=page)
    finally:
        if table.focused is window:
            table.focused = None
        await modal.take_away()


async def show_message_async(text: str, title: str = "") -> None:
    """`show_message` for `async def` methods."""
    await _ask(text, title, {"OK": None})


async def confirm_async(text: str, title: str = "") -> bool:
    """`confirm` for `async def` methods."""
    return bool(await _ask(text, title, {"OK": True, "Cancel": False}))


def show_message(text: str, title: str = "") -> None:
    """Show a text and wait for the OK button. For `def` methods."""
    on_loop(show_message_async, text, title)


def confirm(text: str, title: str = "") -> bool:
    """Ask before doing something: True for OK, False for Cancel. For `def` methods."""
    return bool(on_loop(confirm_async, text, title))


async def on_key(e: ft.KeyboardEvent, form: Form) -> None:
    """A key pressed anywhere in the app, whose main form is `form`."""
    focused = table.with_focus()
    press = _open[-1].press if _open else partial(screens.press, form)
    # Outside a Table, Insert and Delete are for the text.
    alone = _FUNCTION_KEYS if focused is None else (*_FUNCTION_KEYS, "Insert", "Delete")
    if e.ctrl or e.alt or e.key in alone:
        if await press(shortcut_text(e.key, e.ctrl, e.alt, e.shift)):
            return
    if focused is not None and await focused.press(e.key):
        return
    something_open = select_field.open_menu or date_field.open_calendar or menus.opened
    if e.key == "Escape" and not something_open:
        await press("cancel")
    elif e.key == "Enter" and focused is not None:  # a text field does it by itself
        await press("default")
