"""Component tree (spec 8.4)."""

import flet as ft

from pydei.core import Node

from .state import StudioState


def build_tree(state: StudioState) -> ft.Control:
    """One line per component, indented by level; clicking selects."""
    host = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)

    def line(node: Node, level: int) -> list[ft.Control]:
        selected = node.id == state.selected_id
        row = ft.Container(
            content=ft.Text(f"{node.name} : {node.type}"),
            padding=ft.Padding.only(left=4 + 16 * level, top=2, bottom=2),
            bgcolor=ft.Colors.with_opacity(0.3, ft.Colors.BLUE_400) if selected else None,
            on_click=lambda e, node_id=node.id: state.select(node_id),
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
    return host
