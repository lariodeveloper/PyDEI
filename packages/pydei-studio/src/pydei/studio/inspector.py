"""Object Inspector (spec 2026-12-24-inspector-redesign): Properties and Events of the selected
component."""

import asyncio
from collections.abc import Callable

import flet as ft

from pydei.core import (
    PROP_CATEGORIES,
    SIDES,
    Color,
    Node,
    PropSpec,
    Spacing,
    get_spec,
    spacing_sides,
)
from pydei.designer import OperationError, default_handler_name, ops

from .palette import SearchBox, component_icon, section_header
from .pickers import color_square, pick_color, pick_font
from .state import StudioState
from .strings import TEXT


async def ask_event_method(page: ft.Page, suggested: str) -> tuple[str, bool] | None:
    """Method name and sync/async for a new event method; None if cancelled."""
    future: asyncio.Future[tuple[str, bool] | None] = asyncio.get_running_loop().create_future()
    name = ft.TextField(label=TEXT["method_name"], value=suggested, autofocus=True)
    kind = ft.RadioGroup(
        value="sync",
        content=ft.Row(
            [
                ft.Radio(value="sync", label=TEXT["sync"]),
                ft.Radio(value="async", label=TEXT["async"]),
            ]
        ),
    )

    def finish(result: tuple[str, bool] | None) -> None:
        page.pop_dialog()
        if not future.done():
            future.set_result(result)

    def create(e: ft.Event) -> None:
        finish((name.value.strip(), kind.value == "async"))

    name.on_submit = create
    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(TEXT["create"]),
            content=ft.Column([name, kind], tight=True),
            actions=[
                ft.TextButton(TEXT["create"], on_click=create),
                ft.TextButton(TEXT["cancel"], on_click=lambda e: finish(None)),
            ],
        )
    )
    return await future


def _small_button(icon: ft.Icons, tooltip: str, on_click) -> ft.IconButton:
    return ft.IconButton(
        icon, icon_size=14, width=24, height=24, padding=0, tooltip=tooltip, on_click=on_click
    )


class Inspector:
    """The editors are built when the selection changes and only updated otherwise, so the focus
    and the text being typed are kept. `on_event_method(node_id, event, method_name, is_async)`
    opens the event's method."""

    def __init__(self, state: StudioState, on_event_method) -> None:
        self.state = state
        self.on_event_method = on_event_method
        self.editors: dict[str, ft.Control] = {}  # by property; "name" is the component's name
        self.titles: dict[str, ft.Text] = {}
        self.restore: dict[str, ft.IconButton] = {}
        self.steps: dict[str, tuple[ft.IconButton, ft.IconButton]] = {}  # - and + of the numbers
        self.pickers: dict[str, ft.IconButton] = {}  # opens a dialog, or the four sides
        self.event_buttons: dict[str, ft.Button] = {}
        self._box = SearchBox(state, TEXT["search_properties"], self._search)
        self.search = self._box.field
        self._unapplied: Callable[[], bool] | None = None  # asks the field with the focus
        self._open_sides: set[str] = set()  # the spacings shown side by side
        self._syncs: list[Callable[[], None]] = []  # each one updates an editor from the form
        self._collapsed: set[str] = set()
        self._built: tuple | None = None  # what the editors are for
        self._title = ft.Text(weight=ft.FontWeight.W_600, no_wrap=True)
        self._events = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=8)
        self._properties = ft.Column(scroll=ft.ScrollMode.AUTO, spacing=8)
        self.control = ft.Column(expand=True, spacing=8)
        state.listeners.append(self.refresh)
        self.refresh()

    def _node(self, node_id: str | None) -> Node | None:
        doc = self.state.doc
        return ops.find_node(doc, node_id) if doc and node_id else None

    def refresh(self) -> None:
        node = self._node(self.state.selected_id)
        shown = node and (self.state.form_path, node.id, node.type, self.state.revision)
        if node is None or shown != self._built:
            self.state.typing = False  # the focused field, if any, is about to be replaced
            self._unapplied = None
            self._build(node)
            self._built = shown
        if node is not None:
            self._title.value = node.name
            for sync in self._syncs:
                sync()
            self._show_events(node)
        self._update(self.control)

    def _update(self, control: ft.Control) -> None:
        try:
            control.update()
        except RuntimeError:  # not on the page (yet, or any more)
            pass

    def toggle(self, category: str) -> None:
        self._collapsed ^= {category}
        self._build_properties(self._node(self.state.selected_id))
        self.refresh()

    def editing_text(self) -> bool:
        """Whether Ctrl+Z is for a text: one not applied yet, a search or a dialog."""
        return self.state.typing and (self._unapplied is None or self._unapplied())

    def clear_search(self) -> None:
        self._box.clear()

    def _search(self) -> None:
        self._build_properties(self._node(self.state.selected_id))
        self.refresh()

    def _build(self, node: Node | None) -> None:
        self._build_properties(node)
        if node is None:
            self.control.controls = [ft.Text(TEXT["no_selection"], italic=True)]
            return
        icon = ft.Icon(component_icon(node.type), size=20, color=ft.Colors.PRIMARY)
        kind = ft.Text(node.type, size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        tabs = [ft.Tab(label=TEXT["properties"]), ft.Tab(label=TEXT["events"])]
        self._properties.expand = True
        properties = ft.Column([self.search, self._properties], spacing=8)
        views = [
            ft.Container(view, padding=ft.Padding.only(top=8))
            for view in (properties, self._events)
        ]
        self.control.controls = [
            ft.Row([icon, ft.Column([self._title, kind], spacing=0, expand=True)]),
            ft.Tabs(
                length=2,
                expand=True,
                content=ft.Column(
                    [ft.TabBar(tabs=tabs), ft.TabBarView(controls=views, expand=True)],
                    expand=True,
                    spacing=0,
                ),
            ),
        ]

    # Properties

    def _build_properties(self, node: Node | None) -> None:
        for built in (
            self.editors,
            self.titles,
            self.restore,
            self.steps,
            self.pickers,
            self._syncs,
        ):
            built.clear()
        self._properties.controls = []
        if node is None:
            return
        spec = get_spec(node.type)
        text = self._box.text.replace(" ", "_")
        for category in PROP_CATEGORIES:
            in_category = text in category.lower()
            props = [
                p
                for p in (spec.props if spec else ())
                if p.category == category and (in_category or text in p.name)
            ]
            # The first group starts with the name.
            named = category == PROP_CATEGORIES[0] and (in_category or text in "name")
            if not props and not named:
                continue
            opened = bool(text) or category not in self._collapsed
            on_click = None if text else lambda e, name=category: self.toggle(name)
            self._properties.controls.append(section_header(category, opened, on_click))
            if not opened:
                continue
            lines: list[ft.Control] = [self._name_editor(node)] if named else []
            while props:
                prop = props.pop(0)
                line = self._property(node.id, prop)
                if prop.type is int and props and props[0].type is int:  # width and height
                    line = ft.Row([line, self._property(node.id, props.pop(0))], spacing=8)
                    for half in line.controls:
                        half.expand = True
                lines.append(line)
            self._properties.controls.append(
                ft.Container(
                    ft.Column(
                        lines,
                        spacing=8,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=ft.Padding.only(left=4, right=8, bottom=8),
                )
            )

        if not self._properties.controls:
            self._properties.controls.append(
                ft.Text(TEXT["no_properties"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            )

    def _name_editor(self, node: Node) -> ft.Control:
        node_id = node.id

        def current() -> str:
            return self._node(node_id).name

        field = self._text(
            node_id, current, lambda v: self.state.apply(ops.rename_component, node_id, v)
        )
        field.disabled = node is self.state.doc.form  # the form is named after its file
        self.editors["name"] = field
        return ft.Column([ft.Text(TEXT["name"].lower(), size=12), field], spacing=2)

    def _text(self, node_id: str, current: Callable[[], str], apply) -> ft.TextField:
        """A field that applies its text on Enter or when it loses the focus."""
        field = ft.TextField(
            dense=True,
            text_size=13,
            content_padding=ft.Padding.symmetric(horizontal=8, vertical=8),
            error_max_lines=3,
        )
        shown: str | None = None  # the form's value the field was given
        revision = self.state.revision

        def sync() -> None:
            nonlocal shown
            if (value := current()) != shown:  # else keep what is being typed
                field.value = shown = value
                field.error = None

        def commit(e: ft.Event | None) -> None:
            if self._node(node_id) is None:  # deleted, or its form was closed
                return
            if revision != self.state.revision:  # undone: Flutter undid the field's text too
                return
            try:
                if field.value != shown:
                    apply(field.value)
                    sync()
                    field.value = shown  # as the form wrote it: " 020 " is 20
                field.error = None
            except OperationError as exc:
                field.error = str(exc)
            self._update(field)

        def on_focus(e: ft.Event | None) -> None:
            self.state.typing = True
            self._unapplied = lambda: field.value != shown

        def on_blur(e: ft.Event | None) -> None:
            self.state.typing = False
            self._unapplied = None
            commit(e)

        field.on_submit, field.on_focus, field.on_blur = commit, on_focus, on_blur
        self._syncs.append(sync)
        return field

    def _property(self, node_id: str, prop: PropSpec) -> ft.Control:
        def current() -> object:
            return self._node(node_id).props.get(prop.name, prop.default)

        def apply(value: object) -> None:
            self.state.apply(ops.set_prop, node_id, prop.name, value)

        title = ft.Text(prop.name, size=12, expand=True, no_wrap=True)
        restore = _small_button(
            ft.Icons.RESTART_ALT, TEXT["restore_default"], lambda e: apply(prop.default)
        )

        def sync() -> None:
            changed = current() != prop.default
            title.weight = ft.FontWeight.BOLD if changed else None
            restore.visible = changed

        self._syncs.append(sync)
        self.titles[prop.name], self.restore[prop.name] = title, restore
        head = ft.Row([title, restore], spacing=4, height=24)

        if prop.type is bool:
            editor = ft.Switch(scale=0.7, height=24, on_change=lambda e: apply(editor.value))
            self._syncs.append(lambda: setattr(editor, "value", current()))
            head.controls.append(editor)
            self.editors[prop.name] = editor
            return head
        if prop.choices:
            editor = line = ft.Dropdown(
                dense=True,
                height=36,
                trailing_icon=ft.Icon(ft.Icons.EXPAND_MORE, size=12),
                selected_trailing_icon=ft.Icon(ft.Icons.EXPAND_LESS, size=12),
                text_size=13,
                content_padding=ft.Padding.symmetric(horizontal=8, vertical=10),
                options=[ft.DropdownOption(key=c, text=c) for c in prop.choices],
                on_select=lambda e: apply(editor.value),
                expand=True,
            )
            self._syncs.append(lambda: setattr(editor, "value", current()))
            line = ft.Row([editor])
        else:
            editor = line = self._text(node_id, lambda: ops.prop_text(current()), apply)
            editor.hint_text = TEXT["automatic"] if prop.default is None else None
        if prop.type is Color:
            line = ft.Row(
                [self._picker(node_id, prop, pick_color, current, apply), editor], spacing=4
            )
            editor.expand = True
        elif prop.name == "font_family":
            line = ft.Row(
                [editor, self._picker(node_id, prop, pick_font, current, apply)], spacing=4
            )
            editor.expand = True
        elif prop.type is Spacing:
            line = self._spacing(node_id, prop, editor, current, apply)
        elif prop.type in (int, float):

            def step(amount: int) -> None:
                value = current()
                if value is not None or amount > 0:  # there is nothing below automatic
                    apply(max(prop.minimum or 0, (value or 0) + amount))

            less, more = self.steps[prop.name] = (
                _small_button(ft.Icons.REMOVE, TEXT["decrease"], lambda e: step(-1)),
                _small_button(ft.Icons.ADD, TEXT["increase"], lambda e: step(1)),
            )
            editor.expand = True
            line = ft.Row([editor, less, more], spacing=0)
        self.editors[prop.name] = editor
        return ft.Column([head, line], spacing=0)

    def _picker(self, node_id: str, prop: PropSpec, pick, current, apply) -> ft.IconButton:
        """A button that chooses the value in a dialog."""

        async def choose(e: ft.Event) -> None:
            self.state.typing = True  # Delete is for the dialog
            try:
                value = await pick(e.page, current())
            finally:
                self.state.typing = False
            # Its form can be closed in the main window while the dialog is open.
            if value is not None and self._node(node_id) is not None:
                apply(value)

        is_color = prop.type is Color
        tooltip = TEXT["choose_color"] if is_color else TEXT["choose_font"]
        button = _small_button(ft.Icons.EXPAND_MORE, tooltip, choose)
        if is_color:
            self._syncs.append(lambda: setattr(button, "icon", color_square(current())))
        self.pickers[prop.name] = button
        return button

    def _spacing(self, node_id: str, prop: PropSpec, editor, current, apply) -> ft.Control:
        """The text field, and a button that shows one field for each side."""

        def side_field(index: int) -> ft.Control:
            side = SIDES[index]

            def shown() -> str:
                value = current()
                return "" if value is None else str(spacing_sides(value)[index])

            field = self._text(
                node_id, shown, lambda text: apply(ops.set_side(current(), side, text))
            )
            field.expand = True
            self.editors[f"{prop.name}.{side}"] = field
            return ft.Row([ft.Text(side, size=12, width=42), field], spacing=4, expand=True)

        fields = [side_field(i) for i in range(len(SIDES))]
        sides = ft.Column(
            [ft.Row(fields[:2], spacing=8), ft.Row(fields[2:], spacing=8)],
            spacing=4,
            visible=prop.name in self._open_sides,
        )

        def toggle(e: ft.Event | None) -> None:
            self._open_sides ^= {prop.name}
            sides.visible = prop.name in self._open_sides
            self._update(sides)

        button = self.pickers[prop.name] = _small_button(
            ft.Icons.OPEN_IN_FULL, TEXT["each_side"], toggle
        )
        editor.expand = True
        return ft.Column([ft.Row([editor, button], spacing=4), sides], spacing=4)

    # Events

    def _show_events(self, node: Node) -> None:
        spec = get_spec(node.type)
        self.event_buttons.clear()
        self._events.controls = [self._event(node, name) for name in (spec.events if spec else ())]

    def _event(self, node: Node, event: str) -> ft.Control:
        async def create(e: ft.Event) -> None:
            self.state.typing = True
            try:
                answer = await ask_event_method(e.page, default_handler_name(node.name, event))
            finally:
                self.state.typing = False
            if answer and answer[0]:
                await self.on_event_method(node.id, event, answer[0], answer[1])

        async def open_method(e: ft.Event) -> None:
            await self.on_event_method(node.id, event, node.events[event], False)

        method = node.events.get(event)
        button = self.event_buttons[event] = ft.Button(
            TEXT["open"] if method else TEXT["create"],
            height=28,
            on_click=open_method if method else create,
        )
        texts = [
            ft.Text(event, size=13, weight=ft.FontWeight.BOLD if method else None),
            ft.Text(method or "—", size=12, selectable=True, color=ft.Colors.ON_SURFACE_VARIANT),
        ]
        return ft.Row([ft.Column(texts, spacing=0, expand=True), button])
