"""What can be done with the selected components: the keys and the right-click menu
(spec 2026-12-25-copy-paste)."""

import flet as ft

from pydei.core import REGISTRY, ROOTS

from .state import StudioState
from .strings import TEXT

SHORTCUTS = {
    "X": StudioState.cut,
    "C": StudioState.copy,
    "V": StudioState.paste,
    "D": StudioState.duplicate,
}


def press_key(state: StudioState, key: str, ctrl: bool) -> None:
    """A key pressed in the designer. In a text field it edits the text instead."""
    if state.typing:
        return
    if key == "Delete":
        state.delete_selected()
    elif ctrl and key.upper() in SHORTCUTS:
        SHORTCUTS[key.upper()](state)


class ComponentMenu:
    """One menu for all the components in `content`: with one for each, the menus of the
    containers around the component would open too."""

    def __init__(self, state: StudioState, content: ft.Control) -> None:
        self.state = state
        self.control = ft.ContextMenu(content=content, expand=True)

    async def open(self, node_id: str, **position: ft.Offset) -> None:
        """`position` is `global_position` or `local_position`, as in Flet."""
        if node_id not in self.state.selected:
            self.state.select(node_id)
        self.control.items = self._items()
        self.control.update()
        await self.control.open(**position)

    def _items(self) -> list[ft.PopupMenuItem]:
        state = self.state

        def item(name: str, text: str, enabled: bool, action, key: str = "") -> ft.PopupMenuItem:
            muted = ft.Text(key, size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            return ft.PopupMenuItem(
                content=ft.Row([ft.Text(text, expand=True), muted], spacing=24),
                data=name,
                height=32,
                disabled=not enabled,
                on_click=lambda e: action(),
            )

        some = state.doc.form.id not in state.selected
        add_tab = [
            item("add_tab", TEXT["add_tab"], True, lambda: state.add("Tab")),
            ft.PopupMenuItem(),
        ]
        return [
            *(add_tab if state.can_add_tab else []),
            item("cut", TEXT["cut"], some, state.cut, "Ctrl+X"),
            item("copy", TEXT["copy"], some, state.copy, "Ctrl+C"),
            item("paste", TEXT["paste"], state.can_paste, state.paste, "Ctrl+V"),
            item("duplicate", TEXT["duplicate"], some, state.duplicate, "Ctrl+D"),
            item("delete", TEXT["delete"], some, state.delete_selected, "Delete"),
            ft.PopupMenuItem(),
            *(
                item(
                    spec.type,
                    TEXT["wrap_in"].format(type=spec.type),
                    state.can_wrap,
                    lambda type_name=spec.type: state.wrap(type_name),
                )
                for spec in REGISTRY.values()
                if spec.is_container and spec.type not in (*ROOTS, "Tab")
            ),
        ]
