"""Palette and design area (spec 8.3): the form drawn by the runtime renderer, in design mode."""

import flet as ft

from pydei.core import REGISTRY, Node, get_spec
from pydei.designer import OperationError, default_handler_name, ops
from pydei.runtime.renderer import build_control

from .dialogs import show_message
from .event_flow import default_event
from .state import StudioState
from .strings import TEXT

_GROUP = "component"
_SELECTED = ft.Colors.BLUE_400
_SLOT = 16  # thickness of a drop slot
_SLOT_ACTIVE = ft.Colors.with_opacity(0.6, ft.Colors.BLUE_400)


def _feedback(text: str) -> ft.Control:
    """What follows the pointer while dragging (a Card gives the text a Material style)."""
    return ft.Card(
        ft.Container(ft.Text(text), padding=ft.Padding.symmetric(horizontal=12, vertical=6))
    )


def build_palette(state: StudioState) -> ft.Control:
    """One draggable per component type, grouped by category."""
    items: list[ft.Control] = []
    categories: dict[str, list[str]] = {}
    for spec in REGISTRY.values():
        if spec.type != "Form":
            categories.setdefault(spec.category, []).append(spec.type)
    for category, types in categories.items():
        items.append(ft.Text(category, italic=True, color=ft.Colors.ON_SURFACE_VARIANT))
        for type_name in types:
            items.append(
                ft.Draggable(
                    group=_GROUP,
                    data=f"new:{type_name}",
                    content=ft.Container(
                        ft.Text(type_name),
                        padding=ft.Padding.symmetric(horizontal=12, vertical=4),
                    ),
                    content_feedback=_feedback(type_name),
                )
            )
    return ft.Column(items, spacing=2)


def build_design_area(state: StudioState, on_event_method) -> ft.Control:
    """Rebuilt from `state.doc` whenever the state notifies its listeners. A double click opens
    the component's default event method: `on_event_method(node_id, event, name, is_async)`."""
    host = ft.Column(expand=True)

    async def open_default_event(node: Node) -> None:
        state.select(node.id)
        event = default_event(node.type)
        if event is not None:
            name = node.events.get(event) or default_handler_name(node.name, event)
            await on_event_method(node.id, event, name, False)

    def slot(parent: Node, index: int, horizontal: bool, empty: bool) -> ft.Control:
        box = ft.Container(
            content=ft.Text(TEXT["drop_here"], size=11) if empty else None,
            alignment=ft.Alignment.CENTER,
            width=(60 if empty else _SLOT) if horizontal else None,
            height=40 if horizontal or empty else _SLOT,
            border_radius=3,
        )

        def on_will_accept(e: ft.DragWillAcceptEvent) -> None:
            box.bgcolor = _SLOT_ACTIVE
            box.update()

        def on_leave(e: ft.DragTargetLeaveEvent) -> None:
            box.bgcolor = None
            box.update()

        def on_accept(e: ft.DragTargetEvent) -> None:
            box.bgcolor = None
            kind, _, value = str(e.src.data).partition(":")
            try:
                if kind == "new":
                    node = state.apply(ops.add_component, value, parent.id, index)
                    state.select(node.id)
                else:
                    state.apply(ops.move_component, value, parent.id, index)
            except OperationError as exc:
                box.update()
                show_message(e.page, str(exc))

        return ft.DragTarget(
            group=_GROUP,
            content=box,
            on_will_accept=on_will_accept,
            on_leave=on_leave,
            on_accept=on_accept,
        )

    def render(node: Node) -> ft.Control:
        spec = get_spec(node.type)
        is_container = spec is not None and spec.is_container
        children: list[ft.Control] = []
        if is_container:
            horizontal = node.type == "Row"
            empty = not node.children
            children.append(slot(node, 0, horizontal, empty))
            for i, child in enumerate(node.children, start=1):
                children += [render(child), slot(node, i, horizontal, False)]
        control = build_control(node, children)
        if not is_container:
            control = ft.Container(content=control, ignore_interactions=True)
        selected = node.id == state.selected_id
        if selected:
            border_color = _SELECTED
        elif is_container:
            border_color = ft.Colors.OUTLINE_VARIANT
        else:
            border_color = ft.Colors.TRANSPARENT
        framed = ft.GestureDetector(
            on_tap=lambda e, node_id=node.id: state.select(node_id),
            on_double_tap=lambda e, node=node: open_default_event(node),
            content=ft.Container(
                content=control,
                border=ft.Border.all(2 if selected else 1, border_color),
                padding=4 if is_container else 1,
            ),
        )
        expand = bool(node.props.get("expand", False)) or node is state.doc.form
        if node is state.doc.form:
            framed.expand = expand
            return framed
        return ft.Draggable(
            group=_GROUP,
            data=f"move:{node.id}",
            content=framed,
            content_feedback=_feedback(node.name),
            expand=expand,
        )

    def rebuild() -> None:
        host.controls = [render(state.doc.form)] if state.doc is not None else []
        try:
            host.update()
        except RuntimeError:  # not on the page yet
            pass

    state.listeners.append(rebuild)
    rebuild()
    return host
