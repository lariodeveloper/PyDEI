"""Design area (spec 8.3): the form drawn by the runtime renderer, in design mode."""

from collections.abc import Callable

import flet as ft

from pydei.core import Node, get_spec
from pydei.designer import OperationError, image_path, ops
from pydei.runtime.renderer import build_control, flet_color

from .clicks import DoubleClick
from .component_menu import ComponentMenu
from .dialogs import show_message
from .event_flow import open_default_event
from .keys import held_keys
from .state import StudioState
from .strings import TEXT

GROUP = "component"  # what the palette drags and the drop slots accept
_SELECTED = ft.Colors.PRIMARY
_SLOT = 16  # thickness of a drop slot
_SLOT_ACTIVE = ft.Colors.with_opacity(0.6, ft.Colors.PRIMARY)


def feedback(text: str) -> ft.Control:
    """What follows the pointer while dragging (a Card gives the text a Material style)."""
    return ft.Card(
        ft.Container(ft.Text(text), padding=ft.Padding.symmetric(horizontal=12, vertical=6))
    )


def _take_no_focus(control: ft.Control) -> None:
    """Keep the keyboard focus out of the canvas: each change redraws it, and Tab in the Inspector
    would land on a control about to be destroyed."""
    disabled = ft.ControlState.DISABLED
    if isinstance(control, ft.TextField | ft.Button | ft.Checkbox | ft.DropdownM2):
        control.autofocus = False
    if isinstance(control, ft.TextField):
        control.can_request_focus = False
    elif isinstance(control, ft.Button) and not control.disabled:
        # Flet cannot exclude a Button from the focus; a disabled one is, so draw it as enabled.
        control.disabled = True
        control.style = control.style or ft.ButtonStyle()
        control.style.color = {disabled: control.color or ft.Colors.PRIMARY}
        control.style.bgcolor = {disabled: control.bgcolor or ft.Colors.SURFACE_CONTAINER_LOW}
        control.style.elevation = {disabled: 1}
    elif isinstance(control, ft.Checkbox) and not control.disabled:  # the same
        control.disabled = True
        fill = ft.Colors.PRIMARY if control.value else ft.Colors.TRANSPARENT
        border = ft.Colors.PRIMARY if control.value else ft.Colors.ON_SURFACE_VARIANT
        control.fill_color = {disabled: fill}
        control.border_side = {disabled: ft.BorderSide(2, border)}
        control.check_color = ft.Colors.ON_PRIMARY
    elif isinstance(control, ft.DropdownM2):  # without options it takes no focus
        control.options = []
        if not control.disabled:
            control.select_icon_disabled_color = ft.Colors.ON_SURFACE_VARIANT


def _chosen_option(select: ft.DropdownM2) -> ft.Control:
    """A Select with a value: without its options it would show none, and with them it takes the
    focus. A text field has the same look."""
    names = ("value", "label", "disabled", "color", "bgcolor", "border", "content_padding")
    same = {name: getattr(select, name) for name in (*names, "text_size", "text_style")}
    arrow = ft.Icon(ft.Icons.ARROW_DROP_DOWN)
    arrow.color = None if select.disabled else ft.Colors.ON_SURFACE_VARIANT
    return ft.TextField(**same, suffix_icon=arrow, can_request_focus=False)


def _no_image(src: str) -> ft.Control:
    """What stands for an image that is not in the project's assets."""
    muted = ft.Colors.ON_SURFACE_VARIANT
    name = [ft.Text(src, size=11, color=muted)] if src else []
    return ft.Column(
        [ft.Icon(ft.Icons.IMAGE_OUTLINED, size=32, color=muted), *name],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=2,
        tight=True,
    )


def build_design_area(
    state: StudioState, on_event_method, on_picked: Callable[[], None] = lambda: None
) -> ft.Control:
    """Rebuilt from `state.doc` whenever the state notifies its listeners. A double click opens
    the component's default event method: `on_event_method(node_id, event, name, is_async)`.
    `on_picked` is called after a click or a drop, to give the keys to the tree."""
    host = ft.Column(expand=True)
    clicks = DoubleClick()
    menu = ComponentMenu(state, host)

    async def on_click(node: Node) -> None:
        if any(held_keys()):
            state.toggle(node.id)
        elif clicks.again(node.id):
            await open_default_event(state, on_event_method, node)
        else:
            state.select(node.id)
        on_picked()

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
                    moving = state.selected if value in state.selected else [value]
                    state.apply(ops.move_components, moving, parent.id, index)
                on_picked()
            except OperationError as exc:
                box.update()
                show_message(e.page, str(exc))

        return ft.DragTarget(
            group=GROUP,
            content=box,
            on_will_accept=on_will_accept,
            on_leave=on_leave,
            on_accept=on_accept,
        )

    def render(
        node: Node,
        width: bool = True,
        height: bool = True,
        fill: bool = True,
        disabled: bool = False,
        fills_height: bool = False,
    ) -> ft.Control:
        """`width` and `height`: whether the node has a limited size to share among its children;
        `fill`: whether its container can give it the free space. Where Flutter has no limit,
        `expand` would turn the area into a grey box, so the node keeps its natural size.
        `disabled`: one of its containers is; `fills_height`: it has the free height."""
        spec = get_spec(node.type)
        is_container = spec is not None and spec.is_container
        disabled = disabled or bool(node.props.get("disabled", False))
        children: list[ft.Control] = []
        if is_container:
            horizontal = node.type == "Row"
            empty = not node.children
            children.append(slot(node, 0, horizontal, empty))
            wrap, scroll = node.props.get("wrap", False), node.props.get("scroll", False)
            can_fill = width and not wrap if horizontal else height and not scroll
            for i, child in enumerate(node.children, start=1):
                filled = can_fill and bool(child.props.get("expand", False))
                along = filled or bool(wrap)
                w, h = (along, height) if horizontal else (width, filled)
                children += [
                    render(child, w, h, can_fill, disabled, filled and not horizontal),
                    slot(node, i, horizontal, False),
                ]
        control, box = build_control(node, children, fills_height)
        if node.type == "Image":
            path = image_path(state.project.root, control.src)
            if path is None:  # an address outside the project is not opened here
                box.content = _no_image(control.src)
            else:
                control.src = str(path)
        # Hidden or disabled in the app, but it must still be seen, selected and dragged here.
        box.visible, box.tooltip = True, None
        if is_container:
            control.disabled = False
        else:
            control.disabled = disabled
            _take_no_focus(control)
            if node.type == "Select" and control.value:
                box.content.content.content.content = _chosen_option(control)
            box = ft.Container(content=box, ignore_interactions=True)
        selected = node.id in state.selected
        if selected:
            border_color = _SELECTED
        elif is_container:
            border_color = ft.Colors.OUTLINE_VARIANT
        else:
            border_color = ft.Colors.TRANSPARENT
        framed = ft.GestureDetector(
            on_tap=lambda e, node=node: on_click(node),
            on_secondary_tap_up=lambda e, node=node: menu.open(
                node.id, global_position=e.global_position
            ),
            content=ft.Container(
                content=box,
                bgcolor=flet_color(node.props.get("bgcolor")) if node is state.doc.form else None,
                border=ft.Border.all(2 if selected else 1, border_color),
                padding=4 if is_container else 1,
            ),
        )
        if node is state.doc.form:
            framed.expand = True
            return framed
        count = len(state.selected) if selected else 1
        drag = ft.Draggable(
            group=GROUP,
            data=f"move:{node.id}",
            content=framed,
            content_feedback=feedback(
                node.name if count == 1 else TEXT["components_selected"].format(count=count)
            ),
        )
        # A Draggable ignores `expand`. None, not False: Flet treats False as set in a Row(wrap).
        return ft.Container(
            drag,
            expand=(fill and node.props.get("expand", False)) or None,
            opacity=1 if node.props.get("visible", True) else 0.4,
        )

    def rebuild() -> None:
        host.controls = [render(state.doc.form)] if state.doc is not None else []
        try:
            host.update()
        except RuntimeError:  # not on the page yet
            pass

    state.listeners.append(rebuild)
    rebuild()
    return menu.control
