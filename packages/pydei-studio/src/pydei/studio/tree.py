"""Component tree (spec 8.4)."""

import flet as ft

from pydei.core import Node

from .component_menu import ComponentMenu
from .keys import held_keys
from .state import StudioState


def build_tree(state: StudioState) -> ft.Control:
    """One line per component, indented by level; clicking selects, with Ctrl or Shift several."""
    host = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)
    menu = ComponentMenu(state, host)

    def click(node_id: str) -> None:
        ctrl, shift = held_keys()
        action = state.select_to if shift else state.toggle if ctrl else state.select
        action(node_id)

    def line(node: Node, level: int) -> list[ft.Control]:
        selected = node.id in state.selected
        row = ft.Container(
            content=ft.Text(f"{node.name} : {node.type}"),
            padding=ft.Padding.only(left=4 + 16 * level, top=2, bottom=2),
            bgcolor=ft.Colors.SECONDARY_CONTAINER if selected else None,
        )
        row = ft.GestureDetector(
            row,
            on_tap=lambda e, node_id=node.id: click(node_id),
            on_secondary_tap_up=lambda e, node_id=node.id: menu.open(e, node_id),
        )
        return [row] + [c for child in node.children for c in line(child, level + 1)]

    def rebuild() -> None:
        host.controls = line(state.doc.form, 0) if state.doc is not None else []
        try:
            host.update()
        except RuntimeError:  # not on the page yet
            pass

    state.listeners.append(rebuild)
    rebuild()
    return menu.control
