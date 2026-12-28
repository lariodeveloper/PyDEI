"""Designer window (spec 8.2, without the toolbar): palette, tree, design area, inspector."""

import asyncio

import flet as ft

from pydei.designer import OperationError, ProjectError, check_form_name, ops

from . import window_place
from .assets import LOGO_ICO
from .canvas_view import CanvasView, refresh
from .component_menu import press_key
from .design_area import build_design_area
from .dialogs import show_message
from .inspector import Inspector
from .palette import Palette
from .preview import Preview
from .strings import TEXT
from .theme import apply_theme
from .tree import Tree
from .window import Studio

ZOOM_KEYS = {
    **dict.fromkeys(("=", "+", "Numpad Add"), (CanvasView.step, 1)),
    **dict.fromkeys(("-", "Numpad Subtract"), (CanvasView.step, -1)),
    **dict.fromkeys(("0", "Numpad 0"), (CanvasView.zoom_to, 1)),
}


def panel(
    title: str,
    content: ft.Control,
    actions: list[ft.Control] | None = None,
    header_height: int = 18,
    **kwargs,
) -> ft.Container:
    header = ft.Text(title, size=12, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT)
    if actions:
        header.expand = True
        header = ft.Row([header, *actions], spacing=4, height=header_height)
    column = ft.Column([header, content], expand=True, spacing=6)
    # Tab follows the position on the screen, across the panels. Flet has no focus group, but a
    # RadioGroup is one, and does nothing else while it has no Radio. The design area can have one.
    # ponytail: a control of ours in the client, with FocusTraversalGroup, when it is next changed.
    group = (
        column if title in (TEXT["design_area"], TEXT["preview"]) else ft.RadioGroup(content=column)
    )
    return ft.Container(content=group, padding=8, **kwargs)


async def main(page: ft.Page, studio: Studio) -> None:
    """Runs once the main window has loaded the project."""
    if studio.closing:  # closed while this window was opening: close() did not know it
        await page.window.destroy()
        return
    page.title = TEXT["designer_title"]
    window_place.restore(page.window, studio.prefs, "designer")
    page.window.icon = str(LOGO_ICO)
    page.bgcolor = ft.Colors.SURFACE
    apply_theme(page, studio.theme_mode)
    studio.designer_page = page  # close() destroys it even before it has a layout

    def on_window_event(e: ft.WindowEvent) -> None:
        if e.type == ft.WindowEventType.CLOSE:  # closing the designer only hides it
            page.window.visible = False
            page.update()
        elif e.type == ft.WindowEventType.FOCUS and studio.designer_built:
            page.run_task(studio.sync.refresh)  # the code may have changed in the editor
        else:
            window_place.remember(page.window, studio.prefs, "designer", e.type)

    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.update()
    state = studio.state

    state.on_error = lambda text: show_message(page, text)

    async def open_event_method(node_id: str, event: str, method: str, is_async: bool) -> None:
        if await studio.open_event_method(node_id, event, method, is_async):
            inspector.show_events()

    tree = Tree(state, open_event_method)
    no_form = ft.Text(TEXT["no_form"], color=ft.Colors.ON_SURFACE_VARIANT)
    view = CanvasView(studio.prefs)
    surface = build_design_area(state, open_event_method, lambda: tree.focus(), view)
    surface.visible = False
    design = ft.Column(
        [no_form, surface],
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    def undo(e: ft.Event | None = None) -> None:
        page.run_task(studio.sync.undo)

    def redo(e: ft.Event | None = None) -> None:
        page.run_task(studio.sync.redo)

    undo_button, redo_button = (
        ft.IconButton(
            icon, icon_size=16, width=28, height=18, padding=0, tooltip=TEXT[name], on_click=action
        )
        for icon, name, action in (
            (ft.Icons.UNDO, "undo", undo),
            (ft.Icons.REDO, "redo", redo),
        )
    )
    palette = Palette(state)
    inspector = Inspector(state, open_event_method)
    inspector.on_renamed = tree.focus
    sync = studio.sync

    def rename_component(node_id: str, name: str) -> None:
        if node_id == state.doc.form.id:
            try:
                check_form_name(state.form_path.parent, name)
            except ProjectError as exc:
                raise OperationError(str(exc)) from exc
            page.run_task(sync.rename_form, page, state.form_path, name)
            return
        ops.check_component_name(state.doc, node_id, name)  # the field shows what is wrong
        page.run_task(sync.rename_component, node_id, name)

    def show_methods() -> None:
        inspector.methods = tree.methods = sync.methods
        inspector.refresh()
        tree.refresh()

    inspector.on_rename = rename_component
    inspector.on_rename_method = lambda name: page.run_task(sync.rename_method, name)
    inspector.on_unbind = sync.unbind
    sync.on_methods = show_methods
    read = None  # the form whose methods were read

    def read_methods() -> None:
        nonlocal read
        if state.form_path != read:
            read = state.form_path
            sync.methods = inspector.methods = tree.methods = None
            page.run_task(sync.refresh)

    state.listeners.insert(0, read_methods)  # before the ones that show them
    inspector.on_file_added = lambda: studio.files_changed()
    preview = Preview(studio.prefs)
    previewed = None  # the file of the form in the preview
    changing = asyncio.Lock()

    async def show_preview(entering: bool) -> None:
        nonlocal previewed
        async with changing:
            if entering == (previewed is not None) or (entering and state.doc is None):
                return
            if entering:
                tree.focus()  # a field of the Inspector applies its text when it loses the focus
                for _ in range(20):
                    if not state.typing:
                        break
                    await asyncio.sleep(0.02)
                state.typing = False
                await view.keep()
                preview.view.set_mode(view.mode)
                preview.open(state.doc, state.project.root, state.form_path)
            else:
                await preview.press("Escape")  # closes the search of a Select
                view.set_mode(preview.view.mode)
            previewed = state.form_path if entering else None
            for control in designing:
                control.visible = not entering
            previewing.visible = entering
            page.update()
            if not entering:
                tree.focus()

    async def toggle_preview(e: ft.Event | None = None) -> None:
        await show_preview(previewed is None)

    preview_button, back_button = (
        ft.IconButton(
            icon,
            icon_size=16,
            width=28,
            height=18,
            padding=0,
            tooltip=TEXT[name],
            on_click=toggle_preview,
        )
        for icon, name in (
            (ft.Icons.PLAY_CIRCLE_OUTLINE, "open_preview"),
            (ft.Icons.EDIT_OUTLINED, "close_preview"),
        )
    )
    previewing = panel(
        TEXT["preview"], preview.control, [*preview.actions, back_button], 30, expand=True
    )
    previewing.visible = False
    designing = [
        ft.Column(
            [
                panel(TEXT["palette"], palette.control, expand=True),
                ft.Divider(height=1),
                panel(TEXT["tree"], tree.control, expand=True),
            ],
            width=220,
            spacing=0,
        ),
        ft.VerticalDivider(width=1),
        panel(
            TEXT["design_area"],
            design,
            [undo_button, redo_button, *view.actions, preview_button],
            expand=True,
        ),
        ft.VerticalDivider(width=1),
        panel(TEXT["inspector"], inspector.control, width=300),
    ]
    page.add(
        ft.Row(
            [
                *designing,
                previewing,
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=0,
        )
    )

    def refresh_title() -> None:
        """Update only what is different: the page has every panel in it."""
        if no_form.visible != (state.form_path is None):
            no_form.visible = state.form_path is None
            surface.visible = not no_form.visible
            refresh(design)
        for button, can in (
            (preview_button, state.doc is not None),
            (undo_button, state.can_undo),
            (redo_button, state.can_redo),
        ):
            if button.disabled == can:
                button.disabled = not can
                refresh(button)
        title = TEXT["designer_title"]
        if state.form_path is not None:
            title += f" — {state.form_path.stem}{' *' if state.dirty else ''}"
        if page.title != title:
            page.title = title
            page.update()
        if previewed is not None and state.form_path != previewed:
            page.run_task(show_preview, False)

    state.listeners.append(refresh_title)
    refresh_title()

    async def next_panel(step: int) -> None:
        """F6: the search of the palette, the tree, the search of the Inspector."""
        nonlocal panel_at
        panel_at = (panel_at + step) % (3 if state.selected else 2)
        if panel_at == 1:
            tree.focus()
        else:
            await (palette, inspector)[panel_at // 2].search.focus()

    panel_at = 1

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        nonlocal panel_at
        if e.ctrl and e.key.upper() == "P":
            page.run_task(toggle_preview)
            return
        if previewed is not None:  # the other keys are for the form
            if e.ctrl and e.key.upper() == "S":
                studio.save()
            elif e.ctrl and e.key in ZOOM_KEYS:
                action, value = ZOOM_KEYS[e.key]
                page.run_task(action, preview.view, value)
            else:
                page.run_task(preview.press, e.key)
            return
        for i, focused in enumerate((palette.searching, tree.focused, state.typing)):
            if focused:  # Enter takes the focus out of a field, so F6 can be too late to ask
                panel_at = i
                break
        if e.key in ("Enter", " "):
            palette.key_pressed()
        if tree.press(e):
            return
        if e.key == "F6":
            page.run_task(next_panel, -1 if e.shift else 1)
        elif e.key == "F2" and tree.focused:
            page.run_task(inspector.focus_name)
        elif e.ctrl and e.key.upper() == "S":
            studio.save()
        elif e.ctrl and e.key.upper() in ("Z", "Y"):
            if not inspector.editing_text():
                redo() if e.shift or e.key.upper() == "Y" else undo()
        elif e.ctrl and e.key in ZOOM_KEYS:
            action, value = ZOOM_KEYS[e.key]
            page.run_task(action, view, value)
        elif e.key == "Escape":
            palette.clear_search()
            inspector.clear_search()
        elif e.key == "Delete" or e.ctrl:
            press_key(state, e.key, e.ctrl)

    page.on_keyboard_event = on_keyboard

    page.update()
    tree.focus()
    studio.designer_built = True
