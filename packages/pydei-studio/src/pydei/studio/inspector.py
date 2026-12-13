"""Object Inspector (spec 8.5): Properties and Events of the selected component."""

import asyncio

import flet as ft

from pydei.core import Node, PropSpec, get_spec
from pydei.designer import OperationError, default_handler_name, ops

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


def build_inspector(state: StudioState, on_event_method) -> ft.Control:
    """`on_event_method(node_id, event, method_name, is_async)` opens the event's method."""
    host = ft.Column(expand=True)

    def text_editor(node: Node, label: str, value: str, apply) -> ft.TextField:
        field = ft.TextField(label=label, value=value, dense=True)

        def on_focus(e: ft.Event) -> None:
            state.typing = True

        def on_blur(e: ft.Event) -> None:
            state.typing = False
            commit(e)

        def commit(e: ft.Event) -> None:
            if field.value == value:
                return
            try:
                apply(field.value)
            except OperationError as exc:
                field.error = str(exc)
                field.update()

        field.on_submit = commit
        field.on_focus = on_focus
        field.on_blur = on_blur
        return field

    def prop_editor(node: Node, prop: PropSpec) -> ft.Control:
        current = node.props.get(prop.name, prop.default)

        def apply(value: object) -> None:
            state.apply(ops.set_prop, node.id, prop.name, value)

        if prop.choices:
            return ft.Dropdown(
                label=prop.name,
                value=current,
                dense=True,
                options=[ft.DropdownOption(key=c, text=c) for c in prop.choices],
                on_select=lambda e: apply(e.control.value),
            )
        if prop.type is bool:
            return ft.Checkbox(
                label=prop.name, value=current, on_change=lambda e: apply(e.control.value)
            )
        return text_editor(node, prop.name, str(current), apply)

    def properties(node: Node) -> ft.Control:
        name = text_editor(
            node, TEXT["name"], node.name, lambda v: state.apply(ops.rename_component, node.id, v)
        )
        name.disabled = node is state.doc.form  # the form is named after its file
        spec = get_spec(node.type)
        editors = [prop_editor(node, p) for p in spec.props] if spec else []
        return ft.Column([name, *editors], scroll=ft.ScrollMode.AUTO, spacing=8)

    def events(node: Node) -> ft.Control:
        spec = get_spec(node.type)
        rows: list[ft.Control] = []
        for event in spec.events if spec else ():

            async def create(e: ft.Event, event: str = event) -> None:
                state.typing = True
                try:
                    answer = await ask_event_method(e.page, default_handler_name(node.name, event))
                finally:
                    state.typing = False
                if answer and answer[0]:
                    await on_event_method(node.id, event, answer[0], answer[1])

            async def open_method(e: ft.Event, event: str = event) -> None:
                await on_event_method(node.id, event, node.events[event], False)

            bound = event in node.events
            button = ft.Button(
                TEXT["open"] if bound else TEXT["create"],
                on_click=open_method if bound else create,
            )
            rows.append(
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(event, weight=ft.FontWeight.BOLD),
                                ft.Text(node.events.get(event, "—"), selectable=True),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        button,
                    ]
                )
            )
        return ft.Column(rows, scroll=ft.ScrollMode.AUTO, spacing=12)

    def rebuild() -> None:
        state.typing = False  # the focused field, if any, is about to be replaced
        node = (
            ops.find_node(state.doc, state.selected_id) if state.doc and state.selected_id else None
        )
        if node is None:
            host.controls = [ft.Text(TEXT["no_selection"], italic=True)]
        else:
            host.controls = [
                ft.Text(f"{node.name} : {node.type}", weight=ft.FontWeight.BOLD),
                ft.Tabs(
                    length=2,
                    expand=True,
                    content=ft.Column(
                        [
                            ft.TabBar(
                                tabs=[
                                    ft.Tab(label=TEXT["properties"]),
                                    ft.Tab(label=TEXT["events"]),
                                ]
                            ),
                            ft.TabBarView(controls=[properties(node), events(node)], expand=True),
                        ],
                        expand=True,
                    ),
                ),
            ]
        try:
            host.update()
        except RuntimeError:  # not on the page yet
            pass

    state.listeners.append(rebuild)
    rebuild()
    return host
