"""Component tree (spec 8.4), which also has the keys of the designer
(spec 2026-12-26-keyboard-designer)."""

import flet as ft

from pydei.core import Node
from pydei.designer import ops

from .component_menu import ComponentMenu
from .event_flow import open_default_event
from .keys import held_keys
from .state import StudioState
from .strings import TEXT

_HEIGHT = 24  # of a line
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
        self.focused = False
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
        state.listeners.append(self._rebuild)
        self._rebuild()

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
        text = ft.Text(f"{node.name} : {node.type}", no_wrap=True)
        row = ft.GestureDetector(
            ft.Container(
                ft.Row([arrow, text], spacing=2),
                height=_HEIGHT,
                padding=ft.Padding.only(left=12 * level),
                bgcolor=ft.Colors.SECONDARY_CONTAINER if selected else None,
            ),
            on_tap=lambda e: self._click(node.id),
            on_secondary_tap_up=lambda e: self._menu.open(
                node.id, global_position=e.global_position
            ),
        )
        return _Line(content=row, selected=selected, expanded=expanded)

    def _rebuild(self) -> None:
        state, levels = self.state, {}
        before, self._drawn = self._drawn, {}
        for node in state.visible():
            level = levels.setdefault(node.id, 0)
            levels.update({child.id: level + 1 for child in node.children})
            arrow = bool(node.children) and node is not state.doc.form
            has = (node.id in state.selected, arrow and node.id in state.collapsed, arrow)
            key = (node.id, node.name, node.type, level, *has)
            self._drawn[key] = before.get(key) or self._line(node, level)
        self._lines.controls = list(self._drawn.values())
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
