"""Design area (spec 8.3): the form drawn by the runtime renderer, in design mode."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import flet as ft

from pydei.core import SIDES, Node, get_spec, spacing_sides
from pydei.designer import image_path, ops
from pydei.runtime.renderer import build_control, flet_color, show_tab
from pydei.runtime.table import TableView

from .canvas_view import WINDOW, CanvasView, refresh
from .clicks import DoubleClick
from .component_menu import ComponentMenu
from .event_flow import open_default_event
from .keys import held_keys
from .state import StudioState
from .strings import TEXT

GROUP = "component"  # what the palette drags and the canvas accepts
_SELECTED = ft.Colors.PRIMARY
_LINE = 3  # thickness of the line that shows where a component goes
_EDGE = 6  # the border of a container where a component goes beside it, not into it
_SIZE = "size"  # the group of the handles
_GRIP = 8  # a handle, on the screen
_TAG_HEIGHT = 18
_SMALLEST = 8  # what a handle can leave of a component
_PAGE_PADDING = 10  # what Flet leaves around the form in the app
_DIALOG_RADIUS = 28  # of Material
_SAMPLE_ROWS = 3  # in a Table
_OPPOSITE = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
# Where the mouse is in each thing that can be dragged, by its data. Flutter gives a DragTarget
# the corner of what is dragged, not the mouse.
_GRABBED: dict[str, tuple[float, float]] = {}


def feedback(text: str) -> ft.Control:
    """What follows the pointer while dragging (a Card gives the text a Material style)."""
    return ft.Card(
        ft.Container(ft.Text(text), padding=ft.Padding.symmetric(horizontal=12, vertical=6))
    )


def draggable(data: str, content: ft.GestureDetector, shown: ft.Control) -> ft.Draggable:
    """`data` is "new:" and a type, or "move:" and an id."""

    def on_hover(e: ft.HoverEvent) -> None:
        _GRABBED[data] = (e.local_position.x, e.local_position.y)

    content.on_enter = content.on_hover = on_hover
    content.hover_interval = 20
    return ft.Draggable(group=GROUP, data=data, content=content, content_feedback=shown)


@dataclass(frozen=True)
class _Spot:
    """Where a component goes, and what shows it: a side of `mark`, or all of it."""

    parent: Node
    index: int
    mark: str
    side: str = "all"
    at: tuple[int, int] | None = None  # in a Stack: the corner of what is dragged


def _take_no_focus(control: ft.Control) -> None:
    """Keep the keyboard focus out of the canvas: each change redraws it, and Tab in the Inspector
    would land on a control about to be destroyed."""
    disabled = ft.ControlState.DISABLED
    if isinstance(control, TableView):
        control = control.keys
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


def find_image(project: Path, control: ft.Image, box: ft.Container) -> None:
    """Show the file of the project's assets. An address outside it is not opened here."""
    path = image_path(project, control.src)
    if path is None:
        box.content = _no_image(control.src)
    else:
        control.src = str(path)


def root_box(form: Node, box: ft.Container) -> ft.Container:
    """What is behind the components: the page of the app, or the dialog."""
    color = flet_color(form.props.get("bgcolor"))
    if form.type == "Form":
        return ft.Container(box, bgcolor=color, padding=_PAGE_PADDING)
    box.bgcolor = color or ft.Colors.SURFACE_CONTAINER_HIGH
    box.border_radius = _DIALOG_RADIUS
    return box


def sample_rows(table: TableView) -> None:
    """The rows come from the code: these show what the columns are like."""
    titles = [column["title"] for column in table.columns]
    rows = range(1, _SAMPLE_ROWS + 1)
    table.set_rows(tuple(tuple(f"{title} {i}".strip() for title in titles) for i in rows))


def _overlay(**place: object) -> ft.Container:
    """Drawn over a component: it takes no space and no clicks."""
    return ft.Container(ignore_interactions=True, **(dict.fromkeys(_OPPOSITE, 0) | place))


def _axis(node: Node) -> int:
    """0 if the components of the container are side by side, 1 if one is below the other."""
    return 0 if node.type in ("Row", "Grid") else 1


def _obeyed(node: Node, parent: Node | None, fill: bool) -> list[str]:
    """Which of its sizes the layout uses. `fill`: `expand` works in its container."""
    spec, props = get_spec(node.type), node.props
    around = parent.props if parent else {}
    kind = parent.type if parent else None
    decided = set()  # by the container
    if fill and props.get("expand"):
        decided.add("width" if kind == "Row" else "height")
    if kind == "Grid" or around.get("horizontal_alignment") == "stretch":
        decided.add("width")
    if around.get("vertical_alignment") == "stretch":
        decided.add("height")
    if kind == "Stack":
        for name, *ends in (("width", "left", "right"), ("height", "top", "bottom")):
            if all(props.get(end) is not None for end in ends):
                decided.add(name)
    return [n for n in ("width", "height") if spec and spec.prop(n) and n not in decided]


def _nothing() -> None:
    pass


def _is_inside(node: Node, outer: Node | None) -> bool:
    return outer is not None and (
        node is outer or any(_is_inside(node, child) for child in outer.children)
    )


def build_design_area(
    state: StudioState,
    on_event_method,
    on_picked: Callable[[], None] = lambda: None,
    view: CanvasView | None = None,
) -> ft.Control:
    """Rebuilt from `state.doc` whenever the state notifies its listeners. A double click opens
    the component's default event method: `on_event_method(node_id, event, name, is_async)`.
    `on_picked` is called after a click or a drop, to give the keys to the tree.

    The outline, the selection and the line of the insertion are drawn over each component, so
    the sizes are the ones of the app."""
    view = view or CanvasView()
    clicks = DoubleClick()
    outlines: list[ft.Container] = []  # of what is selected
    pulls: dict[str, tuple[Callable, Callable, Callable]] = {}  # the handles on screen

    def on_pull(e: ft.DragTargetEvent) -> None:
        if e.src.data in pulls:
            pulls[e.src.data][0](e)

    def on_pulled(e: ft.DragTargetEvent) -> None:
        if e.src.data in pulls:
            on_pull(e)
            pulls[e.src.data][1]()

    # Out of the canvas, a handle is let go without a change.
    pulling = ft.DragTarget(
        view.control,
        group=_SIZE,
        on_move=on_pull,
        on_accept=on_pulled,
        on_leave=lambda e: pulls[e.src.data][2]() if e.src.data in pulls else None,
    )
    menu = ComponentMenu(state, pulling)
    sizes: dict[str, tuple[float, float]] = {}
    marks: dict[str, ft.Container] = {}
    fit_handles: Callable[[], None] = _nothing  # hides the ones without room
    opened = None  # the form on screen
    shown: _Spot | None = None  # the line on screen
    last: _Spot | None = None  # the last one of this drag

    async def on_click(node: Node) -> None:
        if any(held_keys()):
            state.toggle(node.id)
        elif clicks.again(node.id):
            await open_default_event(state, on_event_method, node)
        else:
            state.select(node.id)
        on_picked()

    def show(spot: _Spot | None) -> None:
        nonlocal shown, last
        before, shown, last = shown, spot, spot or last
        if before and spot and (before.mark, before.side) == (spot.mark, spot.side):
            return
        for each, visible in ((before, False), (spot, True)):
            mark = marks.get(each.mark) if each else None
            if mark is None:
                continue
            mark.visible = visible
            for side, other in _OPPOSITE.items():
                setattr(mark, side, None if each.side == other else 0)
            mark.width = _LINE if each.side in ("left", "right") else None
            mark.height = _LINE if each.side in ("top", "bottom") else None
            whole = each.side == "all"
            mark.bgcolor = None if whole else _SELECTED
            mark.border = ft.Border.all(_LINE, _SELECTED) if whole else None
            mark.update()

    def beside(parent: Node, index: int, after: bool) -> _Spot:
        """Before or after the component at `index`."""
        side = (("left", "right"), ("top", "bottom"))[_axis(parent)][after]
        return _Spot(parent, index + after, parent.children[index].id, side)

    def on_component(parent: Node, index: int) -> Callable[[ft.DragTargetEvent], _Spot]:
        """Before or after a component: the half of it under the mouse."""
        axis = _axis(parent)

        def where(e: ft.DragTargetEvent) -> _Spot:
            size = sizes.get(parent.children[index].id, (0, 0))[axis]
            return beside(parent, index, mouse(e)[axis] > size / 2)

        return where

    def mouse(e: ft.DragTargetEvent) -> tuple[float, float]:
        """What is dragged is not drawn with the zoom, so the grab is in pixels of the screen."""
        x, y = _GRABBED.get(e.src.data, (0, 0))
        return e.local_position.x + x / view.scale, e.local_position.y + y / view.scale

    def at_the_end(container: Node) -> _Spot:
        children = container.children
        if not children:
            return _Spot(container, 0, container.id)
        return beside(container, len(children) - 1, True)

    def abreast(container: Node, point: tuple[float, float]) -> _Spot | None:
        """The place at the height of the mouse in a Column, or at its left in a Row. Beside a
        short container it is in that container. None: only Flutter knows where each one is."""
        props, axis = container.props, _axis(container)
        if container.type == "Grid" or props.get("wrap") or props.get("scroll"):
            return None
        if props.get("alignment", "start") != "start":
            return None
        start = inset(container)[axis]
        for i, child in enumerate(container.children):
            end = start + sizes.get(child.id, (0, 0))[axis]
            if point[axis] < end:
                spec = get_spec(child.type)
                inner = ops.open_tab(child, state.shown_tabs) if child.type == "TabView" else child
                into = spec is not None and spec.is_container and child.type != "Stack" and inner
                if into and start + _EDGE < point[axis] < end - _EDGE:
                    return at_the_end(inner)
                return beside(container, i, point[axis] > (start + end) / 2)
            start = end + props.get("spacing", 10)
        return at_the_end(container)

    def inset(container: Node) -> tuple[int, int]:
        """Left and top of its content, from its own corner."""
        if container is state.doc.form:
            if container.type == "Dialog":
                title = sizes.get("title", (0, 0))[1]
                return 24, 24 + (title + 16 if container.props.get("title") else 0)
            return _PAGE_PADDING, _PAGE_PADDING
        padding = container.props.get("padding", 10 if container.type == "Tab" else 0)
        sides = zip(
            spacing_sides(container.props.get("margin", 0)), spacing_sides(padding), strict=True
        )
        left, top, *_ = (sum(pair) for pair in sides)
        return left, top

    def on_container(container: Node) -> Callable[[ft.DragTargetEvent], _Spot]:
        """On the container itself, not on a component in it."""

        def where(e: ft.DragTargetEvent) -> _Spot:
            target = container
            if target.type == "TabView":
                target = ops.open_tab(target, state.shown_tabs) or target
            children = target.children
            if target.type == "Stack":
                x, y = mouse(e)
                if not str(e.src.data).startswith("new:"):  # the corner, not the mouse
                    held = _GRABBED.get(e.src.data, (0, 0))
                    x, y = x - held[0], y - held[1]
                left, top = inset(target)
                at = (round(x - left), round(y - top))
                return _Spot(target, len(children), target.id, at=at)
            found = abreast(target, mouse(e)) if target is container and children else None
            if found is None and last is not None and last.parent is target:
                return last  # between two of them
            return found or at_the_end(target)

        return where

    def drop(e: ft.DragTargetEvent, spot: _Spot) -> None:
        nonlocal last
        show(None)
        last = None
        kind, _, value = str(e.src.data).partition(":")
        if kind == "new":
            args = (spot.parent.id, spot.index, spot.at)
            node = state.attempt(ops.add_component, value, *args)
            if node is not None:
                state.select(node.id)
        elif _is_inside(spot.parent, ops.find_node(state.doc, value)):
            return  # dropped where it was
        else:
            moving = state.selected if value in state.selected else [value]
            if spot.at is None:
                state.attempt(ops.move_components, moving, spot.parent.id, spot.index)
            else:
                state.attempt(ops.place_components, moving, value, spot.parent.id, spot.at)
        on_picked()

    def target(content: ft.Control, where, **place: object) -> ft.Control:
        found = ft.DragTarget(
            group=GROUP,
            content=content,
            # Flutter also tells the ones of another group.
            on_move=lambda e: None if e.src.data in pulls else show(where(e)),
            on_leave=lambda e: show(None),
            on_accept=lambda e: drop(e, where(e)),
        )
        return ft.Container(found, **place) if place else found

    def edges(parent: Node, index: int) -> list[ft.Control]:
        """The borders of a container, for what goes beside it: its content can cover it all."""
        names = ("left", "right") if _axis(parent) == 0 else ("top", "bottom")
        length = "width" if _axis(parent) == 0 else "height"
        found = []
        for after, name in enumerate(names):
            place = {side: 0 for side in _OPPOSITE if side != _OPPOSITE[name]} | {length: _EDGE}
            spot = beside(parent, index, bool(after))
            found.append(target(ft.Container(), lambda e, spot=spot: spot, **place))
        return found

    def tag(node: Node, parent: Node | None) -> ft.Container:
        """The name of a selected component, above it: inside if its container would cut it."""
        inside = parent is not None and parent.props.get("scroll")
        text = ft.Text(node.name, size=11, color=ft.Colors.ON_PRIMARY, no_wrap=True)
        found = _overlay(
            content=text,
            bgcolor=_SELECTED,
            padding=ft.Padding.symmetric(horizontal=4),
            height=_TAG_HEIGHT,
            top=0 if inside else -_TAG_HEIGHT,
            right=None,
            bottom=None,
            visible=node is not state.doc.form,  # the window already has it
        )
        return view.keep_size(found, ft.Alignment.TOP_LEFT if inside else ft.Alignment.BOTTOM_LEFT)

    def handles(node: Node, names: list[str], label: ft.Container) -> list[ft.Control]:
        """The squares that change the size. The new size is only an outline until the end."""
        nonlocal fit_handles
        props, spec = node.props, get_spec(node.type)
        outline = _overlay(border=ft.Border.all(1, _SELECTED), right=None, bottom=None)
        outline.visible = False
        left, top, right, bottom = spacing_sides(props.get("margin", 0))
        beyond = {"width": -left - right, "height": -top - bottom}  # not part of the size
        if node.type == "Form":
            beyond = dict(zip(beyond, WINDOW, strict=True))

        def limited(name: str, value: float) -> int:
            least = max(spec.prop(name).minimum or 0, props.get(f"min_{name}") or 0, _SMALLEST)
            most = props.get(f"max_{name}")
            return max(round(value if most is None else min(value, most)), least)

        def grip(names: tuple[str, ...]) -> ft.Container:
            start = (0, 0)
            new: dict[str, int] = {}

            def on_hover(e: ft.HoverEvent) -> None:
                """What `follow` gets before the mouse moves: it is told of the corner."""
                nonlocal start
                start = tuple(
                    getattr(e.global_position, n) - getattr(e.local_position, n) for n in "xy"
                )

            def follow(e: ft.DragTargetEvent) -> None:
                now = dict(zip(("width", "height"), sizes.get(node.id, (0, 0)), strict=True))
                moved = {
                    "width": (e.global_position.x - start[0]) / view.scale,
                    "height": (e.global_position.y - start[1]) / view.scale,
                }
                for name in names:
                    new[name] = limited(name, now[name] + beyond[name] + moved[name])
                shown = {name: new.get(name, round(now[name] + beyond[name])) for name in now}
                for name, value in shown.items():
                    setattr(outline, name, value - beyond[name])
                outline.visible = label.visible = True
                label.content.value = "{width} × {height}".format(**shown)
                outline.update()
                label.update()

            def stop() -> None:
                outline.visible, label.visible = False, node is not state.doc.form
                label.content.value = node.name
                outline.update()
                label.update()

            def finish() -> None:
                state.attempt(ops.resize, node.id, new)
                on_picked()

            x, y = (int(name in names) for name in ("width", "height"))
            corner = ft.Alignment(x, y)
            cursors = {
                (1, 0): ft.MouseCursor.RESIZE_LEFT_RIGHT,
                (0, 1): ft.MouseCursor.RESIZE_UP_DOWN,
                (1, 1): ft.MouseCursor.RESIZE_UP_LEFT_DOWN_RIGHT,
            }
            square = ft.GestureDetector(
                ft.Container(bgcolor=_SELECTED),
                mouse_cursor=cursors[x, y],
                on_enter=on_hover,
                on_hover=on_hover,
                hover_interval=20,
            )
            data = "size:" + " ".join(names)
            pulls[data] = (follow, finish, stop)
            # Not `on_pan_update`: a slow pull would move the component instead, whose Draggable
            # starts after a shorter way. Between two of them, the one inside starts.
            nothing = ft.Container(width=0, height=0)
            square = ft.Draggable(group=_SIZE, data=data, content=square, content_feedback=nothing)
            # Inside the component: outside it, Flutter gives it no mouse.
            place = {"left": None if x else 0, "top": None if y else 0, "right": 0, "bottom": 0}
            return ft.Container(square, alignment=corner, data=names, **place)

        both = [tuple(names)] if len(names) == 2 else []
        found = [grip(names) for names in [*((name,) for name in names), *both]]

        def fit() -> None:
            size = dict(zip(("width", "height"), sizes.get(node.id, (0, 0)), strict=True))
            room = {"width": 3 * _GRIP, "height": 2 * _GRIP}
            for each in found:
                each.visible = all(size[n] * view.scale >= room[n] for n in each.data)
                # Not a scale, as the name: it would take the mouse only in its first size.
                square = each.content.content.content
                square.width = square.height = _GRIP / view.scale
                refresh(each)

        fit_handles = fit
        return [outline, *found]

    def render(
        node: Node,
        width: bool = True,
        height: bool = True,
        fill: bool = True,
        disabled: bool = False,
        fills_height: bool = False,
        parent: Node | None = None,
        index: int = 0,
    ) -> ft.Control:
        """`width` and `height`: whether the node has a limited size to share among its children;
        `fill`: whether its container can give it the free space. Where Flutter has no limit,
        `expand` would turn the area into a grey box, so the node keeps its natural size.
        `disabled`: one of its containers is; `fills_height`: it has the free height."""
        props = node.props
        spec = get_spec(node.type)
        is_container = spec is not None and spec.is_container
        disabled = disabled or bool(props.get("disabled", False))
        if parent is not None and parent.type == "Stack":
            left, top, right, bottom = (props.get(side) is not None for side in SIDES)
            placed = left or top or right or bottom
            width, height = (not placed or left and right), (not placed or top and bottom)
        width = width or props.get("width") is not None or node.type == "Stack"
        height = height or props.get("height") is not None or node.type == "Stack"
        if node.type == "Dialog":  # without one, it has the height of its content
            height = props.get("height") is not None
        fills = fills_height or props.get("height") is not None
        children: list[ft.Control] = []
        wrap, scroll = props.get("wrap", False), props.get("scroll", False)
        for i, child in enumerate(node.children if is_container else ()):
            can_fill, w, h = False, width, False
            expand = bool(child.props.get("expand", False))
            if node.type == "Row":
                can_fill = width and not wrap and not scroll
                w, h = can_fill and expand or bool(wrap), height
            elif node.type in ("Form", "Column", "Tab", "Dialog"):
                can_fill = height and not scroll
                h = can_fill and expand
            elif node.type == "TabView":
                h = height and fills
            tall = can_fill and expand and node.type != "Row"
            children.append(render(child, w, h, can_fill, disabled, tall, node, i))
        if is_container and not children and node.type != "TabView":
            hint = ft.Text(TEXT["drop_here"], size=11, no_wrap=True)
            center = ft.Alignment.CENTER
            children = [ft.Container(hint, width=60, height=40, alignment=center, col=99)]
        parent_type = parent.type if parent else None
        control, box = build_control(node, children, fills_height, parent_type)
        if node.type == "Image":
            find_image(state.project.root, control, box)
        elif node.type == "TabView" and node.children:
            opened = ops.open_tab(node, state.shown_tabs)
            show_tab(control, node.children.index(opened))
            control.on_change = None

            async def on_tab(e: ft.Event) -> None:
                await on_click(node.children[int(e.data)])

            control.content.controls[0].on_click = on_tab
        elif node.type in ("Grid", "Table") and not width:
            text = TEXT["needs_width"].format(name=node.name)
            box.content = ft.Text(text, size=11, color=ft.Colors.ERROR)
        elif node.type == "Table" and not control.columns:
            text = TEXT["table_needs_columns"].format(name=node.name)
            box.content = ft.Text(text, size=11, color=ft.Colors.ON_SURFACE_VARIANT)
        elif node.type == "Table":
            sample_rows(control)
            control.list.opacity = 0.5
        # Hidden or disabled in the app, but it must still be seen, selected and dragged here.
        box.visible, box.tooltip = True, None
        # The place in the container is the one of the outermost control, below.
        place = {name: getattr(box, name) for name in ("col", *SIDES)}
        for name in place:
            setattr(box, name, None)
        if is_container:
            control.disabled = False
        else:
            control.disabled = disabled
            _take_no_focus(control)
            if node.type == "Select" and control.value:
                box.content.content.content.content = _chosen_option(control)
            box = ft.Container(content=box, ignore_interactions=True)
        is_form = node is state.doc.form
        is_dialog = node.type == "Dialog"
        if is_dialog:
            box = root_box(node, box)
            if props.get("title"):

                def on_title_size(e: ft.LayoutSizeChangeEvent) -> None:
                    sizes["title"] = (e.width, e.height)

                box.content.controls[0].on_size_change = on_title_size
        elif is_form:
            box = root_box(node, box)
        selected = node.id in state.selected
        outline, tools = [], []
        if selected or is_container:
            color = _SELECTED if selected else ft.Colors.OUTLINE_VARIANT
            # Outside a text, which it would cover.
            around = dict.fromkeys(_OPPOSITE, 0 if is_container else -2)
            around["border_radius"] = _DIALOG_RADIUS if is_dialog else None
            thickness = 2 / view.scale if selected else 1
            outline = [_overlay(border=ft.Border.all(thickness, color), **around)]
            if selected:
                outlines.extend(outline)
        if selected:
            label = tag(node, parent)
            alone = len(state.selected) == 1
            tools = [*(handles(node, _obeyed(node, parent, fill), label) if alone else []), label]
        mark = marks[node.id] = _overlay(visible=False)
        in_flow = parent is not None and parent.type not in ("Stack", "TabView")

        def on_size(e: ft.LayoutSizeChangeEvent) -> None:
            sizes[node.id] = (e.width, e.height)
            if state.selected == [node.id]:
                fit_handles()

        content = ft.Stack(
            [
                box,
                *outline,
                *(edges(parent, index) if is_container and in_flow else []),
                *tools,
                mark,
            ],
            fit=ft.StackFit.PASS_THROUGH,
            clip_behavior=ft.ClipBehavior.NONE,
            on_size_change=on_size,
        )
        if is_container:
            content = target(content, on_container(node))
        elif in_flow:
            content = target(content, on_component(parent, index))
        framed = ft.GestureDetector(
            on_tap=lambda e: on_click(node),
            on_secondary_tap_up=lambda e: menu.open(node.id, global_position=e.global_position),
            content=content,
        )
        if props.get("scroll"):
            framed.on_scroll = lambda e: setattr(view, "in_scroll", True)
        if is_form:
            return framed
        count = len(state.selected) if selected else 1
        text = node.name if count == 1 else TEXT["components_selected"].format(count=count)
        drag = draggable(f"move:{node.id}", framed, feedback(text))
        if is_container and parent.type == "Stack":

            def on_drag_start(e: ft.Event) -> None:
                """Uncover the Stack: a short move ends over the component itself."""
                w, h = sizes.get(node.id, (0, 0))
                border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
                drag.content_when_dragging = ft.Container(width=w, height=h, border=border)
                drag.update()

            drag.on_drag_start = on_drag_start
        # A Draggable ignores `expand`. None, not False: Flet treats False as set in a Row(wrap).
        return ft.Container(
            drag,
            expand=(fill and props.get("expand", False)) or None,
            opacity=1 if props.get("visible", True) else 0.4,
            data=box.data,  # the header of a Tab
            **place,
        )

    def rebuild() -> None:
        nonlocal shown, last, fit_handles, opened
        marks.clear()
        view.fixed.clear()
        pulls.clear()
        outlines.clear()
        shown = last = None
        fit_handles = _nothing
        if state.form_path != opened:
            opened, view.fresh = state.form_path, True
        form = state.doc.form if state.doc is not None else None
        drawn = render(form) if form else None
        fit_handles()
        view.show(form, drawn, lambda e: on_click(form))

    def on_zoom() -> None:
        fit_handles()
        for outline in outlines:
            outline.border = ft.Border.all(2 / view.scale, _SELECTED)
            refresh(outline)

    view.on_zoom = on_zoom
    state.listeners.append(rebuild)
    rebuild()
    return menu.control
