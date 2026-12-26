"""Base class of every PyDEI form (spec 7.2)."""

import inspect
import warnings
from collections.abc import Callable
from pathlib import Path

import flet as ft

from pydei.core import Node, load_form

from .components import COMPONENT_CLASSES, Component
from .events import Event, dispatch, report_error
from .renderer import EVENT_ATTRS, build_control


class Form:
    """Loads the class's .pydeiform and exposes each component as an attribute."""

    components: dict[str, Component]
    controls: list[ft.Control]
    page: ft.Page | None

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
        self.page = None
        self.components = {}
        self.controls = [self._build(self._doc.form)]

    def _build(self, node: Node, parent: Node | None = None) -> ft.Control:
        parent_type = parent.type if parent else None
        in_column = parent_type in ("Form", "Column", "Tab")
        fill_height = in_column and node.props.get("expand", False)
        control, box = build_control(
            node, [self._build(child, node) for child in node.children], fill_height, parent_type
        )
        if node is self._doc.form:
            return control
        component = COMPONENT_CLASSES.get(node.type, Component)(node, control, box, parent_type)
        setattr(self, node.name, component)
        self.components[node.name] = component
        for event, method_name in node.events.items():
            attr = EVENT_ATTRS.get((node.type, event))
            method = self.handler(method_name) if attr else None
            if method is not None:
                first = getattr(control, attr)
                setattr(control, attr, self._flet_handler(method, event, component, first))
        return box

    def _flet_handler(
        self, method: Callable, event: str, component: Component, first: Callable | None
    ) -> Callable:
        """`first` is the handler of the component itself. It returns False if nothing happened."""

        async def on_event(e: object) -> None:
            if first is not None and not first(e):
                return
            data = getattr(e, "data", None)
            await dispatch(method, Event(event, component, data), report_error(self.page))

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
