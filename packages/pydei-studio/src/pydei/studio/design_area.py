"""Design area (spec 8.3): the form drawn by the runtime renderer, in design mode."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import flet as ft

from pydei.core import SIDES, Node, get_spec, spacing_sides
from pydei.designer import image_path, ops
from pydei.runtime import menus
from pydei.runtime.date_field import DateField
from pydei.runtime.radio_field import RadioField
from pydei.runtime.renderer import (
    FlatButton,
    apply_props,
    build_control,
    flet_color,
    page_padding,
    show_tab,
)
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
_SAMPLE_ROWS = 3  # in a Table
_AT_THE_TOP = ("MenuBar", "ToolBar", "ContextMenu")  # what `ops.home` puts there
_OPPOSITE = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
# Where the mouse is in each thing that can be dragged, by its data. Flutter gives a DragTarget
# the corner of what is dragged, not the mouse.
GRABBED: dict[str, tuple[float, float]] = {}


def feedback(text: str) -> ft.Control:
    """What follows the pointer while dragging (a Card gives the text a Material style)."""
    return ft.Card(
        ft.Container(ft.Text(text), padding=ft.Padding.symmetric(horizontal=12, vertical=6))
    )


def draggable(data: str, content: ft.GestureDetector, shown: ft.Control) -> ft.Draggable:
    """`data` is "new:" and a type, or "move:" and an id."""

    def on_hover(e: ft.HoverEvent) -> None:
        GRABBED[data] = (e.local_position.x, e.local_position.y)

    content.on_enter = content.on_hover = on_hover
    content.hover_interval = 20
    return ft.Draggable(group=GROUP, data=data, content=content, content_feedback=shown)


@dataclass(frozen=True)
class Spot:
    """Where a component goes, and what shows it: a side of `mark`, or all of it."""

    parent: Node
    index: int
    mark: str
    side: str = "all"
    at: tuple[int, int] | None = None  # in a Stack: the corner of what is dragged


@ft.control("Container", isolated=True)
class _Slot(ft.Container):
    """The place of a component. Flet does not compare what is in it along with what is around it,
    so it must be updated by itself."""


@dataclass(eq=False)
class _Drawn:
    """A component on screen, kept while it has the same type and the same type of container.
    Each `..._key` has all that its part was drawn from: another key, and the part is redrawn."""

    slot: _Slot
    shell: tuple
    stack: ft.Stack
    mark: ft.Container
    drag: ft.Draggable | None
    control: ft.Control | None = None
    box: ft.Control | None = None
    body: ft.Control | None = None
    kids: list[ft.Control] = field(default_factory=list)
    body_key: tuple = ()
    trim_key: tuple = ()
    outline: ft.Container | None = None
    tag: ft.Container | None = None
    fit: Callable[[], None] | None = None  # hides the handles without room
    pulls: dict[str, tuple[Callable, Callable, Callable]] = field(default_factory=dict)


_SIDE_BY_SIDE = ("Row", "ToolBar", "StatusBar")
# Their controls stay when they change: only the list of what is in them does.
_KEPT = ("Form", "Column", "Row", "ToolBar", "StatusBar", "Grid", "Stack", "Tab")


def _same(some: list[ft.Control], others: list[ft.Control]) -> bool:
    return len(some) == len(others) and all(a is b for a, b in zip(some, others, strict=True))


def _take_no_focus(control: ft.Control) -> None:
    """Keep the keyboard focus out of the canvas: each change redraws it, and Tab in the Inspector
    would land on a control about to be destroyed."""
    disabled = ft.ControlState.DISABLED
    if isinstance(control, TableView):
        for button in control.footer.controls[1:]:
            button.disabled = True
        control = control.keys
    if isinstance(control, ft.TextField | ft.Button | ft.Checkbox | ft.DropdownM2):
        control.autofocus = False
    if isinstance(control, DateField):  # its button would take it: only the icon is drawn
        color = None if control.disabled else ft.Colors.ON_SURFACE_VARIANT
        control.suffix_icon = ft.Icon(ft.Icons.CALENDAR_MONTH, color=color)
    if isinstance(control, ft.TextField):
        control.can_request_focus = False
    elif isinstance(control, ft.Button) and not control.disabled:
        # Flet cannot exclude a Button from the focus; a disabled one is, so draw it as enabled.
        control.disabled = True
        control.style = control.style or ft.ButtonStyle()
        control.style.color = {disabled: control.color or ft.Colors.PRIMARY}
        control.style.bgcolor = {disabled: control.bgcolor or ft.Colors.SURFACE_CONTAINER_LOW}
        control.style.icon_color = control.style.color
        control.style.elevation = {disabled: 0 if isinstance(control, FlatButton) else 1}
    elif isinstance(control, ft.Checkbox) and not control.disabled:  # the same
        control.disabled = True
        fill = ft.Colors.PRIMARY if control.value else ft.Colors.TRANSPARENT
        border = ft.Colors.PRIMARY if control.value else ft.Colors.ON_SURFACE_VARIANT
        control.fill_color = {disabled: fill}
        control.border_side = {disabled: ft.BorderSide(2, border)}
        control.check_color = ft.Colors.ON_PRIMARY
    elif isinstance(control, RadioField):
        lines = control.content.controls[1].controls
        for i, radio in enumerate(control.radios):
            radio.autofocus = False
            if not control.disabled:  # the same, but Flet fades the label of a disabled one
                chosen = radio.value == control.value
                color = ft.Colors.PRIMARY if chosen else ft.Colors.ON_SURFACE_VARIANT
                radio.disabled, radio.fill_color = True, {disabled: color}
                text, radio.label = ft.Text(radio.label, style=radio.label_style), None
                lines[i] = ft.Row([radio, text], spacing=0, tight=True)
    elif isinstance(control, ft.ProgressBar) and control.value is None:
        control.value = 0.3  # one that moves would redraw the canvas all the time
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
        return ft.Container(box, bgcolor=color, padding=page_padding(box, _PAGE_PADDING))
    box.bgcolor = color or ft.Colors.SURFACE_CONTAINER_HIGH
    box.border_radius = form.props.get("border_radius", 28)
    return box


def show_place(name: str, form: str, control: ft.Container) -> None:
    """A FormView without its form."""
    text = TEXT["form_view_chosen" if form else "form_view"].format(name=name, form=form)
    color = ft.Colors.ON_SURFACE_VARIANT
    control.content = ft.Text(text, size=11, color=color)
    control.alignment, control.padding = ft.Alignment.CENTER, 8
    control.border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)


def _holds(node: Node) -> bool:
    """Whether its components are drawn in it. The items of a menu are only in the tree."""
    spec = get_spec(node.type)
    return spec is not None and spec.is_container and node.type != "Menu"


def _drawn_in(node: Node) -> list[Node]:
    return [n for n in node.children if n.type != "ContextMenu"] if _holds(node) else []


def _bars(node: Node) -> int:
    """How many components are at the start of the form, up to its last bar there."""
    top = node.children if node.type == "Form" else []
    count = next((i for i, n in enumerate(top) if n.type not in _AT_THE_TOP), len(top))
    return count if any(n.type in menus.BARS for n in top[:count]) else 0


def _foot(node: Node) -> bool:
    return bool(node.children) and node.children[-1].type == "StatusBar"


def _menu_bar(node: Node, children: list[ft.Control]) -> tuple[ft.Control, ft.Control]:
    """As in the app, but nothing opens."""
    row = ft.Row(children, spacing=0)
    color = flet_color(node.props.get("bgcolor")) or ft.Colors.SURFACE_CONTAINER
    return row, ft.Container(row, bgcolor=color)


def _menu(node: Node) -> tuple[ft.Control, ft.Control]:
    text = ft.Text(node.props.get("text", "Menu"), weight=ft.FontWeight.W_500, no_wrap=True)
    padding = ft.Padding.symmetric(horizontal=8, vertical=8)
    return text, ft.Container(text, height=36, padding=padding)


def sample_rows(table: TableView) -> None:
    """The rows come from the code: these show what the columns are like."""

    def value(column: Mapping[str, object], i: int) -> object:
        if column.get("format") == "number":
            return 1234.5 * i
        if column.get("format") == "date":
            return date(2026, 12, i)
        return f"{column['title']} {i}".strip()

    rows = range(1, _SAMPLE_ROWS + 1)
    found = tuple(tuple(value(column, i) for column in table.columns) for i in rows)
    table.set_rows(found, [None] * len(found))


def sample_chart(chart: ft.Control) -> None:
    """The data comes from the code too."""
    count = max(len(chart.series), 1)
    numbers = ((1200, 800, 500), (1900, 950, 700), (900, 1400, 600), (2300, 1100, 900))
    chart.rows = tuple(
        (label, tuple(row[i % 3] for i in range(count)))
        for label, row in zip("ABCD", numbers, strict=True)
    )
    chart.draw()


def _overlay(**place: object) -> ft.Container:
    """Drawn over a component: it takes no space and no clicks."""
    return ft.Container(ignore_interactions=True, **(dict.fromkeys(_OPPOSITE, 0) | place))


def _axis(node: Node) -> int:
    """0 if the components of the container are side by side, 1 if one is below the other."""
    return 0 if node.type in ("Row", "Grid", "ToolBar", "StatusBar", "MenuBar") else 1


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


def _nothing(*args: object) -> None:
    pass


def is_inside(node: Node, outer: Node | None) -> bool:
    return outer is not None and (
        node is outer or any(is_inside(node, child) for child in outer.children)
    )


def build_design_area(
    state: StudioState,
    on_event_method,
    on_picked: Callable[[], None] = lambda: None,
    view: CanvasView | None = None,
) -> ft.Control:
    """Follows `state.doc` whenever the state notifies its listeners. A double click opens
    the component's default event method: `on_event_method(node_id, event, name, is_async)`.
    `on_picked` is called after a click or a drop, to give the keys to the tree.

    The outline, the selection and the line of the insertion are drawn over each component, so
    the sizes are the ones of the app."""
    view = view or CanvasView()
    clicks = DoubleClick()
    drawn: dict[str, _Drawn] = {}  # by component id
    # The components of now: an undo replaces them all. Each has its container and its number.
    places: dict[str, tuple[Node, Node | None, int]] = {}

    def pull(e: ft.DragTargetEvent, step: int) -> Callable:
        """What a handle does while it is pulled, at the end, and if it is let go outside."""
        alone = drawn.get(state.selected[0]) if len(state.selected) == 1 else None
        return alone.pulls.get(e.src.data, (_nothing,) * 3)[step] if alone else _nothing

    def on_pull(e: ft.DragTargetEvent) -> None:
        pull(e, 0)(e)

    def on_pulled(e: ft.DragTargetEvent) -> None:
        on_pull(e)
        pull(e, 1)()

    # Out of the canvas, a handle is let go without a change.
    pulling = ft.DragTarget(
        view.control,
        group=_SIZE,
        on_move=on_pull,
        on_accept=on_pulled,
        on_leave=lambda e: pull(e, 2)(),
    )
    menu = ComponentMenu(state, pulling)
    sizes: dict[str, tuple[float, float]] = {}
    changed: list[tuple[_Drawn, list[ft.Control]]] = []  # in this turn, and what they had in them
    opened = None  # the form on screen
    framed_as: ft.Control | None = None  # what the window of the form has in it
    shown: Spot | None = None  # the line on screen
    last: Spot | None = None  # the last one of this drag

    async def on_click(node_id: str) -> None:
        if node_id not in places:  # deleted while the click was on its way
            return
        node = places[node_id][0]
        if any(held_keys()):
            state.toggle(node.id)
        elif clicks.again(node.id):
            await open_default_event(state, on_event_method, node)
        else:
            state.select(node.id)
        on_picked()

    def show(spot: Spot | None) -> None:
        nonlocal shown, last
        before, shown, last = shown, spot, spot or last
        if before and spot and (before.mark, before.side) == (spot.mark, spot.side):
            return
        for each, visible in ((before, False), (spot, True)):
            if each is None or each.mark not in drawn:
                continue
            mark = drawn[each.mark].mark
            mark.visible = visible
            for side, other in _OPPOSITE.items():
                setattr(mark, side, None if each.side == other else 0)
            mark.width = _LINE if each.side in ("left", "right") else None
            mark.height = _LINE if each.side in ("top", "bottom") else None
            whole = each.side == "all"
            mark.bgcolor = None if whole else _SELECTED
            mark.border = ft.Border.all(_LINE, _SELECTED) if whole else None
            refresh(mark)

    def beside(parent: Node, index: int, after: bool) -> Spot:
        """Before or after the component at `index`."""
        side = (("left", "right"), ("top", "bottom"))[_axis(parent)][after]
        return Spot(parent, index + after, parent.children[index].id, side)

    def on_component(node_id: str) -> Callable[[ft.DragTargetEvent], Spot]:
        """Before or after a component: the half of it under the mouse."""

        def where(e: ft.DragTargetEvent) -> Spot:
            _, parent, index = places[node_id]
            axis = _axis(parent)
            size = sizes.get(node_id, (0, 0))[axis]
            return beside(parent, index, mouse(e)[axis] > size / 2)

        return where

    def mouse(e: ft.DragTargetEvent) -> tuple[float, float]:
        """What is dragged is not drawn with the zoom, so the grab is in pixels of the screen."""
        x, y = GRABBED.get(e.src.data, (0, 0))
        return e.local_position.x + x / view.scale, e.local_position.y + y / view.scale

    def at_the_end(container: Node) -> Spot:
        seen = _drawn_in(container)
        if not seen:
            return Spot(container, len(container.children), container.id)
        return beside(container, container.children.index(seen[-1]), True)

    def abreast(container: Node, point: tuple[float, float]) -> Spot | None:
        """The place at the height of the mouse in a Column, or at its left in a Row. Beside a
        short container it is in that container. None: only Flutter knows where each one is."""
        props, axis = container.props, _axis(container)
        if container.type == "Grid" or props.get("wrap") or props.get("scroll"):
            return None
        if props.get("alignment", "start") != "start":
            return None
        bars = _bars(container)
        start = 0 if bars else inset(container)[axis]
        for i, child in enumerate(container.children):
            if child.type == "ContextMenu":
                continue
            end = start + sizes.get(child.id, (0, 0))[axis]
            if point[axis] < end:
                inner = ops.open_tab(child, state.shown_tabs) if child.type == "TabView" else child
                into = _holds(child) and child.type != "Stack" and inner
                if into and start + _EDGE < point[axis] < end - _EDGE:
                    return at_the_end(inner)
                return beside(container, i, point[axis] > (start + end) / 2)
            spacing = 4 if container.type == "ToolBar" else 10
            start = end + (0 if i < bars - 1 else props.get("spacing", spacing))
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

    def on_container(node_id: str) -> Callable[[ft.DragTargetEvent], Spot]:
        """On the container itself, not on a component in it."""

        def where(e: ft.DragTargetEvent) -> Spot:
            container = target = places[node_id][0]
            if target.type == "TabView":
                target = ops.open_tab(target, state.shown_tabs) or target
            children = target.children
            if target.type == "Stack":
                x, y = mouse(e)
                if not str(e.src.data).startswith("new:"):  # the corner, not the mouse
                    held = GRABBED.get(e.src.data, (0, 0))
                    x, y = x - held[0], y - held[1]
                left, top = inset(target)
                at = (round(x - left), round(y - top))
                return Spot(target, len(children), target.id, at=at)
            found = abreast(target, mouse(e)) if target is container and children else None
            if found is None and last is not None and last.parent is target:
                return last  # between two of them
            return found or at_the_end(target)

        return where

    def drop(e: ft.DragTargetEvent, spot: Spot) -> None:
        nonlocal last
        show(None)
        last = None
        kind, _, value = str(e.src.data).partition(":")
        if kind == "new":
            args = (spot.parent.id, spot.index, spot.at)
            node = state.attempt(ops.add_component, value, *args)
            if node is not None:
                state.select(node.id)
        elif is_inside(spot.parent, ops.find_node(state.doc, value)):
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
            on_move=lambda e: None if str(e.src.data).startswith("size:") else show(where(e)),
            on_leave=lambda e: show(None),
            on_accept=lambda e: drop(e, where(e)),
        )
        return ft.Container(found, **place) if place else found

    def edges(node: Node, parent: Node) -> list[ft.Control]:
        """The borders of a container, for what goes beside it: its content can cover it all."""
        names = ("left", "right") if _axis(parent) == 0 else ("top", "bottom")
        length = "width" if _axis(parent) == 0 else "height"
        found = []
        for after, name in enumerate(names):
            place = {side: 0 for side in _OPPOSITE if side != _OPPOSITE[name]} | {length: _EDGE}

            def where(e: ft.DragTargetEvent, after: bool = bool(after)) -> Spot:
                return beside(*places[node.id][1:], after)

            found.append(target(ft.Container(), where, **place))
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
        corner = ft.Alignment.TOP_LEFT if inside else ft.Alignment.BOTTOM_LEFT
        found.scale = ft.Scale(1 / view.scale, alignment=corner)  # the same size at any zoom
        return found

    def handles(each: _Drawn, node: Node, names: list[str]) -> list[ft.Control]:
        """The squares that change the size. The new size is only an outline until the end."""
        label, named = each.tag, each.tag.visible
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
                outline.visible, label.visible = False, named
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
            each.pulls[data] = (follow, finish, stop)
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
            for grip in found:
                grip.visible = all(size[n] * view.scale >= room[n] for n in grip.data)
                # Not a scale, as the name: it would take the mouse only in its first size.
                square = grip.content.content.content
                square.width = square.height = _GRIP / view.scale
                refresh(grip)

        each.fit = fit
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
        is_container = _holds(node)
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
        places[node.id] = (node, parent, index)
        children: list[ft.Control] = []
        wrap, scroll = props.get("wrap", False), props.get("scroll", False)
        for child in _drawn_in(node):
            i = node.children.index(child)
            can_fill, w, h = False, width, False
            expand = bool(child.props.get("expand", False))
            if node.type in _SIDE_BY_SIDE:
                can_fill = width and not wrap and not scroll
                w, h = can_fill and expand or bool(wrap), height
            elif node.type in ("Form", "Column", "Tab", "Dialog"):
                can_fill = height and not scroll
                h = can_fill and expand
            elif node.type == "TabView":
                h = height and fills
            tall = can_fill and expand and node.type not in _SIDE_BY_SIDE
            children.append(render(child, w, h, can_fill, disabled, tall, node, i))
        parent_type = parent.type if parent else None
        shell = (node.type, parent_type)
        opened_tab = ops.open_tab(node, state.shown_tabs) if node.type == "TabView" else None
        body_key = (repr(node.props), node.name, width, height, disabled, fills_height)
        if opened_tab is not None:  # the headers are of the TabView
            body_key += (opened_tab.id, *(repr(tab.props) for tab in node.children))
        each = drawn.get(node.id)
        if each is not None and each.shell != shell:
            each = None
        if each is None or each.body_key != body_key or not _same(each.kids, children):
            if each is not None:
                changed.append((each, each.kids))
            each = draw_body(each, node, children, shell, width, disabled, fills_height, opened_tab)
            each.body_key, each.kids = body_key, children
            drawn[node.id] = each
        slot = each.slot
        if parent is not None:
            expand = (fill and props.get("expand", False)) or None
            if node.type == "Tab":  # the TabView decides it
                expand = slot.expand
            opacity = 1 if props.get("visible", True) else 0.4
            if (slot.expand, slot.opacity) != (expand, opacity):
                # None, not False: Flet treats False as set in a Row(wrap).
                slot.expand, slot.opacity = expand, opacity
                changed.append((each, each.kids))
        selected = node.id in state.selected
        count = len(state.selected) if selected else 0
        used = ("scroll", "horizontal_alignment", "vertical_alignment")  # by `tag` and `_obeyed`
        around = (parent.id, *map(parent.props.get, used)) if parent else ()
        trim_key = (count, repr(node.props), node.name, fill, around)
        if each.trim_key != trim_key:
            changed.append((each, each.kids))
            each.trim_key = trim_key
            draw_trim(each, node, parent, is_container, count, fill)
        return slot

    def draw_body(
        each: _Drawn | None,
        node: Node,
        children: list[ft.Control],
        shell: tuple,
        width: bool,
        disabled: bool,
        fills_height: bool,
        opened_tab: Node | None,
    ) -> _Drawn:
        """The component as in the app, in the place it already has if there is one."""
        props, parent_type = node.props, shell[1]
        is_container = _holds(node)
        if is_container and not children and node.type != "TabView":
            hint = ft.Text(TEXT["drop_here"], size=11, no_wrap=True)
            center = ft.Alignment.CENTER
            children = [ft.Container(hint, width=60, height=40, alignment=center, col=99)]
        kept = each is not None and node.type in _KEPT
        if kept and node.type == "Form":  # its bars are not with the rest
            kept = not _bars(node) and not _foot(node) and each.box is each.control
        if node.type == "MenuBar":
            control, box = _menu_bar(node, children)
        elif node.type == "Menu":
            control, box = _menu(node)
        elif kept:
            control, box = each.control, each.box
            if not _same(control.controls, children):
                control.controls = children
            if node.type != "Form":
                box.content = control
                apply_props(node, control, box, parent_type)
        else:
            control, box = build_control(node, children, fills_height, parent_type)
        if node.type == "Image":
            find_image(state.project.root, control, box)
        elif opened_tab is not None:
            show_tab(control, node.children.index(opened_tab))
            control.on_change = None
            tabs = [tab.id for tab in node.children]
            control.content.controls[0].on_click = lambda e: on_click(tabs[int(e.data)])
        elif node.type == "FormView":
            show_place(node.name, props.get("form", ""), control)
        elif node.type in ("Grid", "Table", "Chart") and not width:
            text = TEXT["needs_width"].format(name=node.name)
            box.content = ft.Text(text, size=11, color=ft.Colors.ERROR)
        elif node.type == "Table" and not control.columns:
            text = TEXT["table_needs_columns"].format(name=node.name)
            box.content = ft.Text(text, size=11, color=ft.Colors.ON_SURFACE_VARIANT)
        elif node.type == "Table":
            sample_rows(control)
            control.list.opacity = 0.5
        elif node.type == "Chart":
            sample_chart(control)
            control.opacity = 0.7
        # Hidden or disabled in the app, but it must still be seen, selected and dragged here.
        box.visible, box.tooltip = True, None
        # The place in the container is the one of the outermost control, the slot.
        place = {name: getattr(box, name) for name in ("col", *SIDES)}
        for name in place:
            setattr(box, name, None)
        body = box
        if is_container:
            control.disabled = False
        else:
            control.disabled = disabled
            _take_no_focus(control)
            if isinstance(control, ft.DropdownM2) and control.value:
                box.content.content.content.content = _chosen_option(control)
            body = ft.Container(content=box, ignore_interactions=True)
        if node.type == "Dialog":
            body = root_box(node, box)
            if props.get("title"):

                def on_title_size(e: ft.LayoutSizeChangeEvent) -> None:
                    sizes["title"] = (e.width, e.height)

                body.content.controls[0].on_size_change = on_title_size
        elif node.type == "Form" and each is not None:
            body = each.body
            body.bgcolor = flet_color(props.get("bgcolor"))
            body.content, body.padding = box, page_padding(box, _PAGE_PADDING)
        elif node.type == "Form":
            body = root_box(node, box)
        if each is None:
            each = draw_shell(node, shell, is_container)
        each.control, each.box, each.body = control, box, body
        for name, value in place.items():
            setattr(each.slot, name, value if name != "col" else value or 12)  # 12: Flet's
        each.slot.data = box.data  # the header of a Tab
        each.trim_key = ()
        return each

    def draw_shell(node: Node, shell: tuple, is_container: bool) -> _Drawn:
        """What takes the mouse, around a component. It stays: what it needs to know of the
        component comes from `places`."""
        node_id, parent_type = node.id, shell[1]
        mark = _overlay(visible=False)

        def on_size(e: ft.LayoutSizeChangeEvent) -> None:
            sizes[node_id] = (e.width, e.height)
            if state.selected == [node_id]:
                fit_handles()

        content = stack = ft.Stack(
            fit=ft.StackFit.PASS_THROUGH, clip_behavior=ft.ClipBehavior.NONE, on_size_change=on_size
        )
        if is_container:
            content = target(content, on_container(node_id))
        elif parent_type not in (None, "Stack", "TabView"):
            content = target(content, on_component(node_id))
        framed = ft.GestureDetector(
            on_tap=lambda e: on_click(node_id),
            on_secondary_tap_up=lambda e: menu.open(node_id, global_position=e.global_position),
            content=content,
        )
        drag = None
        if parent_type is not None:
            drag = draggable(f"move:{node_id}", framed, feedback(node.name))
            if is_container and parent_type == "Stack":

                def on_drag_start(e: ft.Event) -> None:
                    """Uncover the Stack: a short move ends over the component itself."""
                    w, h = sizes.get(node_id, (0, 0))
                    border = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
                    drag.content_when_dragging = ft.Container(width=w, height=h, border=border)
                    refresh(drag)

                drag.on_drag_start = on_drag_start
        # A Draggable ignores `expand`, and a slot does not.
        slot = _Slot(drag or framed)
        return _Drawn(slot, shell, stack, mark, drag)

    def draw_trim(
        each: _Drawn, node: Node, parent: Node | None, is_container: bool, count: int, fill: bool
    ) -> None:
        """What is over the component: the outline, the handles, the name and the edges.
        `count`: how many are selected with it, or 0 if it is not."""
        each.outline = each.tag = each.fit = None
        each.pulls = {}
        outline, tools = [], []
        if count or is_container:
            color = _SELECTED if count else ft.Colors.OUTLINE_VARIANT
            # Outside a text, which it would cover.
            around = dict.fromkeys(_OPPOSITE, 0 if is_container else -2)
            around["border_radius"] = (
                node.props.get("border_radius", 28) if node.type == "Dialog" else None
            )
            thickness = 2 / view.scale if count else 1
            outline = [_overlay(border=ft.Border.all(thickness, color), **around)]
        if count:
            each.outline, each.tag = outline[0], tag(node, parent)
            tools = [each.tag]
            if count == 1:
                tools = [*handles(each, node, _obeyed(node, parent, fill)), each.tag]
        in_flow = parent is not None and parent.type not in ("Stack", "TabView")
        beyond = edges(node, parent) if is_container and in_flow else []
        each.stack.controls = [each.body, *outline, *beyond, *tools, each.mark]
        if each.drag is not None:
            several = TEXT["components_selected"].format(count=count)
            text = node.name if count < 2 else several
            each.drag.content_feedback = feedback(text)
        framed = each.drag.content if each.drag else each.slot.content
        scrolls = node.props.get("scroll")
        framed.on_scroll = (lambda e: setattr(view, "in_scroll", True)) if scrolls else None

    def fit_handles() -> None:
        for node_id in state.selected:
            if node_id in drawn and drawn[node_id].fit:
                drawn[node_id].fit()

    def send() -> None:
        """Update what changed. A component that goes from one container to another must leave
        before it arrives: Flet forgets the controls that leave, even the ones it just got."""
        order: dict[int, tuple[bool, _Drawn]] = {}
        for each, before in changed:
            left = {id(kid) for kid in before} - {id(kid) for kid in each.kids}
            order[id(each)] = (bool(left) or order.get(id(each), (False,))[0], each)
        for _, each in sorted(order.values(), key=lambda pair: not pair[0]):
            refresh(each.slot)

    def rebuild() -> None:
        nonlocal last, opened, framed_as
        show(None)
        last = None
        form = state.doc.form if state.doc is not None else None
        if state.form_path != opened:
            opened, view.fresh = state.form_path, True
            drawn.clear()
        changed.clear()
        places.clear()
        slot = render(form) if form else None
        for node_id in drawn.keys() - places.keys():
            del drawn[node_id]
        if slot is None or slot is not framed_as:
            framed_as = slot
            view.show(form, slot, lambda e: on_click(form.id))
        else:
            view.change(form)
            send()
        fit_handles()

    def on_zoom() -> None:
        fit_handles()
        for each in drawn.values():
            if each.outline:
                each.outline.border = ft.Border.all(2 / view.scale, _SELECTED)
                each.tag.scale.scale = 1 / view.scale
                refresh(each.outline)
                refresh(each.tag)

    view.on_zoom = on_zoom
    state.listeners.append(rebuild)
    rebuild()
    return menu.control
