"""From an event in the designer to its method in the editor (spec 2026-12-13-designer-editor).

When the form's .py is open in a tab, the tab's text wins: the method is inserted there as an
edit and the file on disk is left alone. The code is edited before the event is bound, so a
failed edit leaves the form untouched.
"""

from collections.abc import Awaitable, Callable

from pydei.core import Node, get_spec, is_valid_method_name
from pydei.designer import (
    CodeEditError,
    default_handler_name,
    ensure_method,
    find_method,
    plan_method,
    user_class_name,
    user_path,
)

from .editor_area import EditorArea
from .state import StudioState


def default_event(node_type: str) -> str | None:
    """The event a double click creates: the component's first one."""
    spec = get_spec(node_type)
    return spec.events[0] if spec is not None and spec.events else None


async def open_default_event(state: StudioState, on_event_method, node: Node) -> None:
    """A double click on a component, or Enter: `on_event_method(node_id, event, name, False)`."""
    state.select(node.id)
    event = default_event(node.type)
    if event is not None:
        name = node.events.get(event) or default_handler_name(node.name, event)
        await on_event_method(node.id, event, name, False)


async def open_event_method(
    state: StudioState,
    editor: EditorArea,
    node_id: str,
    event: str,
    method_name: str,
    is_async: bool,
    written: Callable[[], Awaitable[None]] | None = None,
) -> bool:
    """Add the method if missing, bind the event, and show the method in the editor. True: the
    method is new. `written` is called when the code has it, before the event does.

    Raises CodeEditError or OSError before binding anything."""
    if not is_valid_method_name(method_name):
        raise CodeEditError(f"Invalid method name {method_name!r}")
    path = user_path(state.form_path)
    class_name = user_class_name(state.form_path.stem)
    if editor.tabs.find(path) is not None:  # settle a change on disk (reload?) before editing
        await editor.open(path, preview=False)
    text = await editor.text_of(path)
    if text is not None:
        insert = plan_method(text, class_name, method_name, is_async)
        if insert is not None:
            await editor.insert(path, insert.line, insert.text)
        created = insert is not None
    else:
        created = ensure_method(path, class_name, method_name, is_async)
    if written is not None:
        await written()
    state.bind_event(node_id, event, method_name)

    await editor.open(path, preview=False)
    if editor.tabs.find(path) is None:  # could not open it (open showed why)
        return created
    text = await editor.text_of(path)
    found = find_method(text, class_name, method_name)
    if found is None:  # ponytail: changed between the edit and now; nothing to show
        return created
    line, column = found
    uri = path.as_uri()
    if created:  # select the `pass`, ready to type over
        body = text.split("\n")[line]  # as Monaco: splitlines() also breaks at \x0c, \x85...
        start = len(body) - len(body.lstrip())
        await editor.editor.reveal(uri, line + 1, start + 1, len(body.strip()))
    else:
        await editor.editor.reveal(uri, line, column, len(method_name))
    return created
