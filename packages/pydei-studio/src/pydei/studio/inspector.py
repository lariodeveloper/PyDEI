"""Object Inspector (spec 2026-12-24-inspector-redesign): Properties and Events of the selected
component."""

import asyncio
from collections.abc import Callable, Iterable
from functools import partial

import flet as ft

from pydei.core import (
    PROP_CATEGORIES,
    SIDES,
    Color,
    Columns,
    Date,
    FormName,
    IconName,
    Mask,
    MenuName,
    Node,
    Options,
    PropSpec,
    Shortcut,
    Spacing,
    get_spec,
    node_props,
    spacing_sides,
)
from pydei.designer import FormMethods, OperationError, default_handler_name, list_screens, ops

from .palette import SearchBox, component_icon, section_header
from .pickers import (
    color_square,
    pick_color,
    pick_columns,
    pick_date,
    pick_font,
    pick_icon,
    pick_image,
    pick_mask,
    pick_options,
    pick_shortcut,
)
from .state import StudioState
from .strings import TEXT

_NO_NAME = "."  # nothing has this name, and a key of the list cannot be empty
_MIXED = object()  # the value of a property that is not the same in every selected component


def _common_props(specs: list[dict[str, PropSpec]]) -> list[PropSpec]:
    """The properties of the first one that all have. The default can be another one."""

    def same(prop: PropSpec, other: PropSpec | None) -> bool:
        return other is not None and (prop.type, prop.choices) == (other.type, other.choices)

    first, *others = specs
    return [p for p in first.values() if all(same(p, s.get(p.name)) for s in others)]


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


def _labelled(name: str, editor: ft.Control, expand: bool | None = None) -> ft.Control:
    """The name is in another control, so a screen reader needs it here too."""
    return ft.MergeSemantics(content=ft.Semantics(content=editor, label=name), expand=expand)


class Inspector:
    """The editors are built when the selection changes and only updated otherwise, so the focus
    and the text being typed are kept. `on_event_method(node_id, event, method_name, is_async)`
    opens the event's method."""

    def __init__(self, state: StudioState, on_event_method) -> None:
        self.state = state
        self.on_event_method = on_event_method
        self.on_renamed: Callable[[], None] = lambda: None  # Enter in the name
        self.on_rename: Callable[[str, str], None] = lambda node_id, name: self.state.apply(
            ops.rename_component, node_id, name
        )
        self.on_rename_method: Callable[[str], None] = lambda name: None
        self.on_unbind: Callable[[str, str], None] = lambda node_id, event: None
        self.methods: FormMethods | None = None  # in the code; None: not known
        self.on_file_added: Callable[[], None] = lambda: None  # an image, maybe
        self.editors: dict[str, ft.Control] = {}  # by property; "name" is the component's name
        self.titles: dict[str, ft.Text] = {}
        self.restore: dict[str, ft.IconButton] = {}
        self.steps: dict[str, tuple[ft.IconButton, ft.IconButton]] = {}  # - and + of the numbers
        self.pickers: dict[str, ft.IconButton] = {}  # opens a dialog, or the four sides
        self.event_buttons: dict[str, ft.Button] = {}
        self.event_menus: dict[str, ft.PopupMenuButton] = {}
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

    def _nodes(self, node_ids: Iterable[str]) -> list[Node]:
        """The components, or none if one is gone: deleted, or its form was closed."""
        found = [ops.find_node(self.state.doc, i) for i in node_ids] if self.state.doc else []
        return [] if None in found else found

    def _parent_type(self, node: Node) -> str | None:
        found = ops.find_parent(self.state.doc, node.id)
        return found[0].type if found else None

    def _props(self, node: Node) -> dict[str, PropSpec]:
        """Its properties, by name. The ones its container gives it come first."""
        props = node_props(node.type, self._parent_type(node))
        own = len(node_props(node.type))
        return {p.name: p for p in (*props[own:], *props[:own])}

    def refresh(self) -> None:
        nodes = self._nodes(self.state.selected)
        kinds = ((n.id, n.type, self._parent_type(n)) for n in nodes)
        shown = (self.state.form_path, self.state.revision, *kinds)
        if not nodes or shown != self._built:
            self.state.typing = False  # the focused field, if any, is about to be replaced
            self._unapplied = None
            self._build(nodes)
            self._built = shown
        if len(nodes) > 1:
            self._title.value = TEXT["components_selected"].format(count=len(nodes))
        elif nodes:
            self._title.value = nodes[0].name
            self._show_events(nodes[0])
        for sync in self._syncs:
            sync()
        self._update(self.control)

    def _update(self, control: ft.Control) -> None:
        try:
            control.update()
        except RuntimeError:  # not on the page (yet, or any more)
            pass

    def toggle(self, category: str) -> None:
        self._collapsed ^= {category}
        self._build_properties(self._nodes(self.state.selected))
        self.refresh()

    def editing_text(self) -> bool:
        """Whether Ctrl+Z is for a text: one not applied yet, a search or a dialog."""
        return self.state.typing and (self._unapplied is None or self._unapplied())

    async def focus_name(self) -> None:
        """F2: show the name, whatever hides it."""
        if len(self.state.selected) != 1:
            return
        self._tabs.selected_index = 0
        self.search.value = ""
        self._collapsed.discard(PROP_CATEGORIES[0])
        self._search()
        await self.editors["name"].focus()

    def show_events(self) -> None:
        if len(self.state.selected) == 1:
            self._tabs.selected_index = 1
            self._update(self._tabs)

    def clear_search(self) -> None:
        self._box.clear()

    def _search(self) -> None:
        self._build_properties(self._nodes(self.state.selected))
        self.refresh()

    def _build(self, nodes: list[Node]) -> None:
        self._build_properties(nodes)
        if not nodes:
            self.control.controls = [ft.Text(TEXT["no_selection"], italic=True)]
            return
        types = {node.type for node in nodes}
        name = component_icon(nodes[0].type) if len(types) == 1 else ft.Icons.SELECT_ALL
        icon = ft.Icon(name, size=20, color=ft.Colors.PRIMARY)
        kind = ft.Text(
            ", ".join(sorted(types)), size=12, no_wrap=True, color=ft.Colors.ON_SURFACE_VARIANT
        )
        header = ft.Row([icon, ft.Column([self._title, kind], spacing=0, expand=True)])
        self._properties.expand = True
        properties = ft.Column([self.search, self._properties], spacing=8, expand=True)
        if len(nodes) > 1:  # an event has one method for each component
            self.event_buttons.clear()
            self.control.controls = [header, properties]
            return
        tabs = [ft.Tab(label=TEXT["properties"]), ft.Tab(label=TEXT["events"])]
        views = [
            ft.Container(view, padding=ft.Padding.only(top=8))
            for view in (properties, self._events)
        ]
        self._tabs = ft.Tabs(
            length=2,
            expand=True,
            content=ft.Column(
                [ft.TabBar(tabs=tabs), ft.TabBarView(controls=views, expand=True)],
                expand=True,
                spacing=0,
            ),
        )
        self.control.controls = [header, self._tabs]

    # Properties

    def _build_properties(self, nodes: list[Node]) -> None:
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
        if not nodes:
            return
        common = _common_props([self._props(node) for node in nodes])
        ids = tuple(node.id for node in nodes)
        text = self._box.text.replace(" ", "_")
        for category in PROP_CATEGORIES:
            in_category = text in category.lower()
            props = [
                p for p in common if p.category == category and (in_category or text in p.name)
            ]
            # The first group starts with the name.
            first = category == PROP_CATEGORIES[0] and len(nodes) == 1
            named = first and (in_category or text in "name")
            if not props and not named:
                continue
            opened = bool(text) or category not in self._collapsed
            on_click = None if text else lambda e, name=category: self.toggle(name)
            self._properties.controls.append(section_header(category, opened, on_click))
            if not opened:
                continue
            lines: list[ft.Control] = [self._name_editor(nodes[0])] if named else []
            while props:
                prop = props.pop(0)
                line = self._property(ids, prop)
                if prop.type is int and props and props[0].type is int:  # width and height
                    line = ft.Row([line, self._property(ids, props.pop(0))], spacing=8)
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
            return self._nodes([node_id])[0].name

        field = self._text((node_id,), current, lambda v: self.on_rename(node_id, v))
        self.editors["name"] = field
        commit = field.on_submit

        def on_submit(e: ft.Event | None) -> None:
            commit(e)
            if not field.error:
                self.on_renamed()

        field.on_submit = on_submit
        title = TEXT["name"].lower()
        return ft.Column([ft.Text(title, size=12), _labelled(title, field)], spacing=2)

    def _text(self, node_ids: tuple[str, ...], current: Callable[[], str], apply) -> ft.TextField:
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
            if not self._nodes(node_ids):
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

    def _property(self, node_ids: tuple[str, ...], prop: PropSpec) -> ft.Control:
        def values() -> dict[str, object]:
            return {n.id: n.props.get(prop.name, default(n)) for n in self._nodes(node_ids)}

        def default(node: Node) -> object:
            return self._props(node)[prop.name].default

        def current() -> object:
            first, *others = values().values()
            return first if all(value == first for value in others) else _MIXED

        def change(new: dict[str, object]) -> None:
            self.state.apply(ops.set_props, prop.name, new)

        def apply(value: object) -> None:
            change(dict.fromkeys(node_ids, value))

        title = ft.Text(prop.name, size=12, expand=True, no_wrap=True)
        restore = _small_button(
            ft.Icons.RESTART_ALT,
            TEXT["restore_default"],
            lambda e: change({n.id: default(n) for n in self._nodes(node_ids)}),
        )

        def sync() -> None:
            defaults = {n.id: default(n) for n in self._nodes(node_ids)}
            changed = values() != defaults
            title.weight = ft.FontWeight.BOLD if changed else None
            restore.visible = changed

        self._syncs.append(sync)
        self.titles[prop.name], self.restore[prop.name] = title, restore
        head = ft.Row([title, restore], spacing=4, height=24)

        if prop.type is bool:
            editor = ft.Switch(scale=0.7, height=24, on_change=lambda e: apply(editor.value))

            def sync_switch() -> None:
                value = current()
                editor.value = value is True
                mixed = f" ({TEXT['mixed']})" if value is _MIXED else ""
                title.value = prop.name + mixed

            self._syncs.append(sync_switch)
            head.controls.append(_labelled(prop.name, editor))
            self.editors[prop.name] = editor
            return head
        if prop.type in (Options, Columns):
            pick, text = pick_options, TEXT["option_count"]
            if prop.name == "series":
                pick, text = partial(pick_options, series=True), TEXT["series_count"]
            elif prop.type is Columns:
                pick, text = pick_columns, TEXT["column_count"]
            editor = ft.OutlinedButton(
                height=32, on_click=self._chooser(node_ids, pick, current, apply)
            )

            def sync_count() -> None:
                value = current()
                count = text.format(count=len(value)) if value != _MIXED else ""
                editor.content = count or TEXT["mixed"]

            self._syncs.append(sync_count)
            self.editors[prop.name] = editor
            return ft.Column([head, _labelled(prop.name, editor)], spacing=0)
        nodes = self._nodes(node_ids)
        one_select = (
            prop.name == "value" and len(nodes) == 1 and nodes[0].type in ("Select", "RadioGroup")
        )
        names, nothing = [], TEXT["form_from_code"]
        if prop.type is FormName:
            names = ["", *list_screens(self.state.form_path)]
        elif prop.type is MenuName:
            all_nodes = self.state.doc.iter_nodes()
            names = ["", *(n.name for n in all_nodes if n.type == "ContextMenu")]
            nothing = TEXT["no_menu"]
        if prop.choices or one_select or names:
            editor = line = ft.Dropdown(
                dense=True,
                height=36,
                trailing_icon=ft.Icon(ft.Icons.EXPAND_MORE, size=12),
                selected_trailing_icon=ft.Icon(ft.Icons.EXPAND_LESS, size=12),
                text_size=13,
                content_padding=ft.Padding.symmetric(horizontal=8, vertical=10),
                on_select=lambda e: apply(editor.value if editor.value != _NO_NAME else ""),
                expand=True,
            )

            def sync_choice() -> None:
                value = current()
                node = self._nodes(node_ids)[0]
                choices = list(node.props.get("options", ()) if one_select else prop.choices or ())
                if names:
                    gone = [value] if value is not _MIXED and value not in names else []
                    choices = [name or _NO_NAME for name in (*names, *gone)]
                    value = value or _NO_NAME
                if choices != [option.key for option in editor.options]:
                    editor.options = [
                        ft.DropdownOption(key=c, text=nothing if c == _NO_NAME else c)
                        for c in choices
                    ]
                editor.value = None if value is _MIXED else value
                editor.hint_text = TEXT["mixed"] if value is _MIXED else None

            self._syncs.append(sync_choice)
            line = ft.Row([_labelled(prop.name, editor, expand=True)])
        else:
            automatic = TEXT["automatic"] if prop.default is None else None
            if prop.type is Date:
                automatic = TEXT["date_format"]
            editor = self._value_text(node_ids, current, ops.prop_text, apply, automatic)
            line = _labelled(prop.name, editor)
        if prop.type is Color:
            line.expand = True
            picker = self._picker(node_ids, prop, pick_color, current, apply)
            line = ft.Row([picker, line], spacing=4)
        elif prop.type is Date:
            line.expand = True

            def write(value: str) -> None:  # as if typed: the field shows what is wrong with it
                editor.value = value
                editor.on_submit(None)

            picker = self._picker(node_ids, prop, pick_date, current, write)
            picker.icon = ft.Icons.CALENDAR_MONTH_OUTLINED
            line = ft.Row([line, picker], spacing=4)
        elif prop.type is Mask:
            line.expand = True
            picker = self._picker(node_ids, prop, pick_mask, current, apply)
            line = ft.Row([line, picker], spacing=4)
        elif prop.type is IconName:
            line.expand = True
            picker = self._picker(node_ids, prop, pick_icon, current, apply)
            line = ft.Row([line, picker], spacing=4)
        elif prop.type is Shortcut:
            line.expand = True
            picker = self._picker(node_ids, prop, pick_shortcut, current, apply)
            picker.icon = ft.Icons.KEYBOARD_OUTLINED
            line = ft.Row([line, picker], spacing=4)

            def sync_owner() -> None:
                other = ops.shortcut_owner(self.state.doc, node_ids[0])
                alone = len(node_ids) == 1 and other is not None
                editor.helper = TEXT["shortcut_taken"].format(name=other.name) if alone else None
                editor.helper_max_lines = 2

            self._syncs.append(sync_owner)
        elif prop.name == "font_family":
            line.expand = True
            picker = self._picker(node_ids, prop, pick_font, current, apply)
            line = ft.Row([line, picker], spacing=4)
        elif prop.name == "src":
            line.expand = True

            async def pick(page: ft.Page, src: str | None) -> str | None:
                chosen = await pick_image(page, src, self.state.project.root)
                if chosen:
                    self.on_file_added()
                return chosen

            picker = self._picker(node_ids, prop, pick, current, apply)
            line = ft.Row([line, picker], spacing=4)
        elif prop.type is Spacing:
            line = self._spacing(node_ids, prop, line, values, current, change)
        elif prop.type in (int, float):

            def step(amount: int) -> None:
                least = prop.minimum or 0
                new = {
                    i: max(least, (value or 0) + amount)
                    for i, value in values().items()
                    if value is not None or amount > 0  # there is nothing below automatic
                }
                if new:
                    change(new)

            less, more = self.steps[prop.name] = (
                _small_button(
                    ft.Icons.REMOVE, TEXT["decrease"].format(name=prop.name), lambda e: step(-1)
                ),
                _small_button(
                    ft.Icons.ADD, TEXT["increase"].format(name=prop.name), lambda e: step(1)
                ),
            )
            line.expand = True
            line = ft.Row([line, less, more], spacing=0)
        self.editors[prop.name] = editor
        return ft.Column([head, line], spacing=0)

    def _value_text(self, node_ids, current, to_text, apply, hint=None) -> ft.TextField:
        """The field of a value that can be mixed: then it is empty."""

        def shown() -> str:
            value = current()
            return "" if value is _MIXED else to_text(value)

        field = self._text(node_ids, shown, apply)
        self._syncs.append(
            lambda: setattr(field, "hint_text", TEXT["mixed"] if current() is _MIXED else hint)
        )
        return field

    def _chooser(self, node_ids: tuple[str, ...], pick, current, apply) -> Callable:
        """What a button does to choose the value in a dialog."""

        async def choose(e: ft.Event) -> None:
            self.state.typing = True  # Delete is for the dialog
            try:
                value = current()
                value = await pick(e.page, None if value is _MIXED else value)
            finally:
                self.state.typing = False
            # Its form can be closed in the main window while the dialog is open.
            if value is not None and self._nodes(node_ids):
                apply(value)

        return choose

    def _picker(
        self, node_ids: tuple[str, ...], prop: PropSpec, pick, current, apply
    ) -> ft.IconButton:
        is_color = prop.type is Color
        tooltips = {"src": TEXT["choose_image"], "font_family": TEXT["choose_font"]}
        if prop.type is Date:
            tooltips[prop.name] = TEXT["choose_date"]
        elif prop.type is Mask:
            tooltips[prop.name] = TEXT["choose_mask"]
        elif prop.type is IconName:
            tooltips[prop.name] = TEXT["pick_icon"]
        elif prop.type is Shortcut:
            tooltips[prop.name] = TEXT["choose_shortcut"]
        choose = self._chooser(node_ids, pick, current, apply)
        button = _small_button(
            ft.Icons.EXPAND_MORE, tooltips.get(prop.name, TEXT["choose_color"]), choose
        )
        if is_color:

            def sync_square() -> None:
                value = current()
                button.icon = color_square(None if value is _MIXED else value)

            self._syncs.append(sync_square)
        self.pickers[prop.name] = button
        return button

    def _spacing(self, node_ids, prop: PropSpec, editor, values, current, change) -> ft.Control:
        """The text field, and a button that shows one field for each side."""

        def side_field(index: int) -> ft.Control:
            side = SIDES[index]

            def to_text(value: object) -> str:
                return "" if value is None else str(spacing_sides(value)[index])

            def apply(text: str) -> None:
                change({i: ops.set_side(value, side, text) for i, value in values().items()})

            field = self._value_text(node_ids, current, to_text, apply)
            self.editors[f"{prop.name}.{side}"] = field
            labelled = _labelled(f"{prop.name} {side}", field, expand=True)
            return ft.Row([ft.Text(side, size=12, width=42), labelled], spacing=4, expand=True)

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
        method = node.events.get(event)
        known = self.methods
        missing = bool(method and known and known.complete and method not in known.names)

        async def create(e: ft.Event) -> None:
            suggested = method or default_handler_name(node.name, event)
            self.state.typing = True
            try:
                answer = await ask_event_method(e.page, suggested)
            finally:
                self.state.typing = False
            if answer and answer[0]:
                await self.on_event_method(node.id, event, answer[0], answer[1])

        async def open_method(e: ft.Event) -> None:
            await self.on_event_method(node.id, event, method, False)

        opens = method and not missing
        button = self.event_buttons[event] = ft.Button(
            TEXT["open"] if opens else TEXT["create"],
            height=28,
            on_click=open_method if opens else create,
        )
        texts = [
            ft.Text(event, size=13, weight=ft.FontWeight.BOLD if method else None),
            self._method_menu(node, event, missing, create),
        ]
        return ft.Row([ft.Column(texts, spacing=0, expand=True), button])

    def _method_menu(self, node: Node, event: str, missing: bool, create) -> ft.Control:
        """The name of the event's method, which opens a menu."""
        method = node.events.get(event)

        def item(text: str, action, **kwargs) -> ft.PopupMenuItem:
            return ft.PopupMenuItem(text, height=32, on_click=action, **kwargs)

        def bind(name: str) -> ft.PopupMenuItem:
            action = lambda e: self.state.bind_event(node.id, event, name)  # noqa: E731
            return item(name, action, icon=ft.Icons.CHECK if name == method else None)

        handlers = [bind(name) for name in (self.methods.handlers if self.methods else ())]
        color = ft.Colors.ERROR if missing else ft.Colors.ON_SURFACE_VARIANT
        name = ft.Text(method or "—", size=12, color=color, no_wrap=True, expand=True)
        warning = [ft.Icon(ft.Icons.WARNING_AMBER, size=14, color=color)] if missing else []
        menu = self.event_menus[event] = ft.PopupMenuButton(
            content=ft.Row([*warning, name, ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=16)], spacing=4),
            tooltip=TEXT["method_missing"] if missing else TEXT["choose_method"],
            items=[
                *handlers,
                *([ft.PopupMenuItem()] if handlers else []),
                item(TEXT["new_method"], create),
                item(
                    TEXT["rename_method"],
                    lambda e: self.on_rename_method(method),
                    disabled=not method,
                ),
                item(TEXT["unbind"], lambda e: self.on_unbind(node.id, event), disabled=not method),
            ],
        )
        return menu
