"""Base class of every PyDEI form (spec 7.2)."""

import inspect
import warnings
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.core import Node, load_form

from .components import COMPONENT_CLASSES, Button, Component
from .events import Event, dispatch, report_error
from .renderer import EVENT_ATTRS, build_control
from .typed_field import TypedField
from .updates import call_on_loop, reach


class Form:
    """Loads the class's .pydeiform and exposes each component as an attribute."""

    components: dict[str, Component]
    controls: list[ft.Control]
    _page: ft.Page | None
    _close_window: Callable[[], Awaitable[None]] | None = None  # when `on_close` has a method

    def __init__(self) -> None:
        cls = next((c for c in type(self).__mro__ if "__pydeiform__" in c.__dict__), None)
        if cls is None:
            raise TypeError(
                f"{type(self).__name__} has no __pydeiform__ (use the generated UI class)"
            )
        path = Path(inspect.getfile(cls)).with_name(cls.__pydeiform__)
        self._doc, issues = load_form(path)
        for issue in issues:
            warnings.warn(f"{path.name}: {issue.path}: {issue.message}", stacklevel=2)
        self._page = None
        self.components = {}
        self.controls = [self._build(self._doc.form)]

    @property
    def page(self) -> ft.Page | None:
        """The Flet page. What an event method changes in it shows when the method ends."""
        if self._page is not None:
            reach(self._page)
        return self._page

    @page.setter
    def page(self, page: ft.Page | None) -> None:
        self._page = page

    def close(self) -> None:
        """Close the window, like its X: the form's `on_close` can still keep it open."""
        if self._page is not None:
            close = self._close_window or self._page.window.close
            call_on_loop(self._page.run_task, close)

    def _build(self, node: Node, parent: Node | None = None) -> ft.Control:
        parent_type = parent.type if parent else None
        # A dialog with the height of its content has no free height to give.
        tight = parent_type == "Dialog" and parent.props.get("height") is None
        in_column = parent_type in ("Form", "Column", "Tab", "Dialog") and not tight
        fill_height = in_column and node.props.get("expand", False)
        control, box = build_control(
            node, [self._build(child, node) for child in node.children], fill_height, parent_type
        )
        if node is self._doc.form:
            return box
        if tight:
            box.expand = None
        component = COMPONENT_CLASSES.get(node.type, Component)(node, control, box, parent_type)
        setattr(self, node.name, component)
        self.components[node.name] = component
        for event, method_name in node.events.items():
            attr = EVENT_ATTRS.get((node.type, event))
            method = self.handler(method_name) if attr else None
            if method is not None:
                first = getattr(control, attr)
                setattr(control, attr, self._flet_handler(method, event, component, first))
        if node.type == "TextField" and control.on_submit is None:
            control.on_submit = self._default_clicker(control)
        elif isinstance(control, TypedField):
            control.on_enter = self._default_clicker(control)
        return box

    def _default_clicker(self, field: ft.TextField) -> Callable:
        """Enter in a text field clicks the default button. Flutter takes the focus out of the
        field, so it goes back if the form is still there."""

        async def on_submit(e: object) -> None:
            if await self._press("default") and self._stays():
                await field.focus()

        return on_submit

    def _stays(self) -> bool:
        return self._page is not None

    def _button(self, role: str) -> Button | None:
        """The first button with the property `role`: "default" or "cancel"."""
        buttons = (c for c in self.components.values() if isinstance(c, Button))
        return next((b for b in buttons if getattr(b, role)), None)

    async def _press(self, role: str) -> bool:
        """Click the button with this role, if the user could. False: there is none."""
        button = self._button(role)
        if button is None:
            return False
        if button._usable() and button._control.on_click is not None:
            await button._control.on_click(None)
        return True

    def _flet_handler(
        self, method: Callable, event: str, component: Component, first: Callable | None
    ) -> Callable:
        """`first` is the handler of the component itself. It returns False if nothing happened.
        The one returned here gives False if the method failed."""

        async def on_event(e: object) -> bool:
            if first is not None:
                goes_on = first(e)
                if not (await goes_on if inspect.isawaitable(goes_on) else goes_on):
                    return True
            data = getattr(e, "data", None)
            return await dispatch(method, Event(event, component, data), report_error(self._page))

        return on_event

    def load_event(self) -> Event | None:
        """The on_load event, if the form has a method bound to it."""
        return Event("on_load", None, None) if "on_load" in self._doc.form.events else None

    def handler(self, name: str) -> Callable | None:
        """The method `name` of this form, or None (with a warning) if it does not exist."""
        method = getattr(self, name, None)
        if not callable(method):
            warnings.warn(f"{type(self).__name__} has no method {name}", stacklevel=2)
            return None
        return method
