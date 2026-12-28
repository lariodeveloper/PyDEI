"""Component tree (spec 8.4), which also has the keys of the designer
(spec 2026-12-26-keyboard-designer)."""

import flet as ft

from pydei.core import Node, can_contain, get_spec
from pydei.designer import ops
from pydei.designer.code import FormMethods

from .canvas_view import refresh
from .component_menu import ComponentMenu
from .design_area import GRABBED, GROUP, Spot, draggable, feedback, is_inside
from .event_flow import open_default_event
from .keys import held_keys
from .state import StudioState
from .strings import TEXT

_HEIGHT = 24  # of a line
_INDENT = 12  # of each level
_ARROWS = {f"Arrow {name}": name.lower() for name in ("Up", "Down", "Left", "Right")}


@ft.control("Semantics", isolated=True)
class _Line(ft.Semantics):
    """Never changed, only replaced, so Flet does not need to compare what is in it."""


class Tree:
    """One line per component, indented by level; clicking selects, with Ctrl or Shift several.
    `on_event_method` is the one of the design area."""

    def __init__(self, state: StudioState, on_event_method) -> None:
        self.state = state
        self.on_event_method = on_event_method
        self.methods: FormMethods | None = None  # in the code; None: not known
        self.focused = False
        self._marks: dict[str, ft.Container] = {}  # by component: where a drag goes
        self._marked: ft.Container | None = None  # the one on screen
        self._drawn: dict[tuple, ft.Control] = {}  # the lines, by all that they show
        self._shown: str | None = None  # the component the tree scrolled to
        self._scrolled = self._height = 0.0
        self._announcer = ft.SemanticsService()
        # Flutter moves the focus with the arrows, but not out of a text field.
        self._keys = ft.TextField(
            read_only=True,
            show_cursor=False,
            width=1,
            height=1,
            opacity=0,
            border=ft.NoInputBorder(),
            on_focus=lambda e: self._focus(True),
            on_blur=lambda e: self._focus(False),
        )
        self._lines = ft.Column(
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            on_scroll=self._on_scroll,
            on_size_change=self._on_size,
        )
        self._menu = ComponentMenu(state, self._lines)
        self.control = ft.Container(
            ft.Column([self._keys, self._menu.control], spacing=0, expand=True),
            expand=True,
            border_radius=4,
        )
        self._focus(False)
        state.listeners.append(self.refresh)
        self.refresh()

    # Focus

    def _focus(self, focused: bool) -> None:
        self.focused = focused
        color = ft.Colors.PRIMARY if focused else ft.Colors.TRANSPARENT
        self.control.border = ft.Border.all(1, color)
        self._update(self.control)

    def focus(self) -> None:
        self._run(self._keys.focus)

    def _run(self, action, *args, **kwargs) -> None:
        try:
            page = self.control.page
        except RuntimeError:  # not on the page yet
            return
        page.run_task(action, *args, **kwargs)

    def _update(self, control: ft.Control) -> None:
        try:
            control.update()
        except RuntimeError:  # not on the page yet
            pass

    # Keys

    def press(self, e: ft.KeyboardEvent) -> bool:
        """A key pressed in the window. False: it is not for the tree."""
        node = ops.find_node(self.state.doc, self.state.selected_id) if self.state.doc else None
        if not self.focused or self.state.doc is None:
            return False
        if e.alt and e.key in _ARROWS:
            self.state.move(_ARROWS[e.key])
        elif e.key in _ARROWS or e.key in ("Home", "End"):
            self.state.navigate(_ARROWS.get(e.key, e.key.lower()), e.shift)
            self._announce()
        elif e.key == "Enter" and node is not None:
            self._run(open_default_event, self.state, self.on_event_method, node)
            self.focus()  # Enter takes it out of a text field
        elif node is not None and (e.key == "Context Menu" or (e.shift and e.key == "F10")):
            position = ft.Offset(_HEIGHT, self._top(node.id) - self._scrolled + _HEIGHT)
            self._run(self._menu.open, node.id, local_position=position)
        else:
            return False
        return True

    def _announce(self) -> None:
        """Tell a screen reader what is selected: the focus did not move."""
        if len(self.state.selected) > 1:
            text = TEXT["components_selected"].format(count=len(self.state.selected))
        else:
            node = ops.find_node(self.state.doc, self.state.cursor)
            text = f"{node.name}, {node.type}"
        self._run(self._announcer.announce_message, text)

    # Lines

    def _click(self, node_id: str) -> None:
        ctrl, shift = held_keys()
        state = self.state
        action = state.select_to if shift else state.toggle if ctrl else state.select
        action(node_id)
        self.focus()

    def _line(self, node: Node, level: int) -> ft.Control:
        state = self.state
        selected = node.id in state.selected
        arrow, expanded = ft.Container(width=16), None
        if node.children and node is not state.doc.form:
            expanded = node.id not in state.collapsed
            arrow = ft.Container(
                ft.Icon(
                    ft.Icons.EXPAND_MORE if expanded else ft.Icons.CHEVRON_RIGHT,
                    size=16,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                on_click=lambda e: state.toggle_collapsed(node.id),
            )
        text = ft.Text(f"{node.name} : {node.type}", no_wrap=True, expand=True)
        text.overflow = ft.TextOverflow.ELLIPSIS  # the mark is always in sight
        row = ft.GestureDetector(
            ft.Container(
                ft.Row([arrow, text, *self._event_mark(node)], spacing=2),
                height=_HEIGHT,
                padding=ft.Padding.only(left=_INDENT * level, right=4),
                bgcolor=ft.Colors.SECONDARY_CONTAINER if selected else None,
            ),
            on_tap=lambda e: self._click(node.id),
            on_secondary_tap_up=lambda e: self._menu.open(
                node.id, global_position=e.global_position
            ),
        )
        if node is not state.doc.form:
            row = draggable(f"move:{node.id}", row, feedback(node.name))
        mark = self._marks[node.id] = ft.Container(ignore_interactions=True, visible=False, right=0)
        target = ft.DragTarget(
            group=GROUP,
            content=ft.Stack([row, mark], height=_HEIGHT),
            on_move=lambda e: self._over(node.id, e),
            on_leave=lambda e: self._show(None),
            on_accept=lambda e: self._drop(node.id, e),
        )
        return _Line(content=target, selected=selected, expanded=expanded)

    def _missing(self, node: Node) -> list[str]:
        """The methods of its events that the code does not have."""
        known = self.methods
        if known is None or not known.complete:
            return []
        return [method for method in node.events.values() if method not in known.names]

    def _event_mark(self, node: Node) -> list[ft.Control]:
        if missing := self._missing(node):
            text = TEXT["method_missing_named"].format(method=", ".join(missing))
            return [ft.Icon(ft.Icons.WARNING_AMBER, size=14, color=ft.Colors.ERROR, tooltip=text)]
        text = "\n".join(f"{event}: {method}" for event, method in node.events.items())
        color = ft.Colors.ON_SURFACE_VARIANT
        return [ft.Icon(ft.Icons.BOLT, size=14, color=color, tooltip=text)] if text else []

    # Drag

    def _spot(self, node_id: str, e: ft.DragTargetEvent) -> Spot | None:
        """Where what is over a line goes: before it, after it, or in the middle, into it."""
        node = ops.find_node(self.state.doc, node_id) if self.state.doc else None
        if node is None:
            return None
        kind, _, value = str(e.src.data).partition(":")
        dragged = ops.find_node(self.state.doc, value) if kind == "move" else None
        type_name = dragged.type if dragged else value
        y = e.local_position.y + GRABBED.get(e.src.data, (0, 0))[1]
        spec = get_spec(node.type)
        takes = spec is not None and spec.is_container and can_contain(node.type, type_name)
        found = ops.find_parent(self.state.doc, node_id)
        if found is None or (takes and _HEIGHT / 3 < y < _HEIGHT * 2 / 3):
            return Spot(node, len(node.children), node_id)
        after = y > _HEIGHT / 2
        if after and takes and node.children and node_id not in self.state.collapsed:
            return Spot(node, 0, node_id, "bottom")  # the next line is its first one
        parent, index = found
        return Spot(parent, index + after, node_id, "bottom" if after else "top")

    def _over(self, node_id: str, e: ft.DragTargetEvent) -> None:
        if not str(e.src.data).startswith("size:"):  # Flutter also tells of another group
            self._show(self._spot(node_id, e))

    def _show(self, spot: Spot | None) -> None:
        mark = self._marks.get(spot.mark) if spot else None
        if self._marked not in (None, mark):
            self._marked.visible = False
            refresh(self._marked)
        self._marked = mark
        if mark is None:
            return
        whole = spot.side == "all"
        look = {
            "visible": True,
            "top": None if spot.side == "bottom" else 0,
            "bottom": None if spot.side == "top" else 0,
            "height": None if whole else 2,
            "left": 0 if whole else _INDENT * (self._level(spot.parent) + 1),
            "bgcolor": None if whole else ft.Colors.PRIMARY,
            "border": ft.Border.all(2, ft.Colors.PRIMARY) if whole else None,
        }
        if any(getattr(mark, name) != value for name, value in look.items()):
            for name, value in look.items():
                setattr(mark, name, value)
            refresh(mark)

    def _level(self, node: Node) -> int:
        found = ops.find_parent(self.state.doc, node.id)
        return self._level(found[0]) + 1 if found else 0

    def _drop(self, node_id: str, e: ft.DragTargetEvent) -> None:
        self._show(None)
        state, spot = self.state, self._spot(node_id, e)
        kind, _, value = str(e.src.data).partition(":")
        if spot is None:
            return
        if kind == "new":
            if node := state.attempt(ops.add_component, value, spot.parent.id, spot.index):
                state.select(node.id)
        else:
            dragged = ops.find_node(state.doc, value)
            if dragged is None or is_inside(spot.parent, dragged):
                return
            moving = state.selected if value in state.selected else [value]
            state.attempt(ops.move_components, moving, spot.parent.id, spot.index)
        self.focus()

    def refresh(self) -> None:
        state, levels = self.state, {}
        before, self._drawn = self._drawn, {}
        for node in state.visible():
            level = levels.setdefault(node.id, 0)
            levels.update({child.id: level + 1 for child in node.children})
            arrow = bool(node.children) and node is not state.doc.form
            has = (node.id in state.selected, arrow and node.id in state.collapsed, arrow)
            events = (*node.events.items(), *self._missing(node))
            key = (node.id, node.name, node.type, level, *has, events)
            self._drawn[key] = before.get(key) or self._line(node, level)
        self._lines.controls = list(self._drawn.values())
        shown = {key[0] for key in self._drawn}
        self._marks = {i: mark for i, mark in self._marks.items() if i in shown}
        self._update(self._lines)
        if self.state.cursor != self._shown:
            self._shown = self.state.cursor
            self._scroll_to(self._shown)

    # Scrolling

    def _on_scroll(self, e: ft.OnScrollEvent) -> None:
        self._scrolled = e.pixels

    def _on_size(self, e: ft.LayoutSizeChangeEvent) -> None:
        self._height = e.height

    def _top(self, node_id: str | None) -> int:
        order = [n.id for n in self.state.visible()]
        return order.index(node_id) * _HEIGHT if node_id in order else 0

    def _scroll_to(self, node_id: str | None) -> None:
        """Bring the line in sight, moving as little as possible."""
        top = self._top(node_id)
        low = top + _HEIGHT - self._height
        if node_id and self._height and not low <= self._scrolled <= top:
            self._scrolled = min(max(self._scrolled, low), top)
            self._run(self._lines.scroll_to, offset=self._scrolled, duration=0)
