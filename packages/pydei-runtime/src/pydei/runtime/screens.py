"""The forms shown inside others, by a FormView: which ones are in sight, their events, and the
keys and the closing of the window, which go to them too."""

import asyncio
import gc
import weakref
from collections.abc import Callable
from importlib import import_module
from typing import TYPE_CHECKING

from . import menus
from .events import Event, dispatch, report_error

if TYPE_CHECKING:
    from .components import FormView
    from .form import Form

roots: list["Form"] = []  # the one of the window, and the open dialogs
guard: Callable[[], None] | None = None  # makes the window ask before it closes
_in_sight: list["Form"] = []
_placed: list[tuple[weakref.ref, weakref.ref]] = []  # each screen, and the last FormView it was in


def start(ask: Callable[[], None]) -> None:
    """A window opens."""
    global guard
    guard = ask
    for found in (roots, _in_sight, _placed, menus.opened):
        found.clear()


def views_in_sight(form: "Form") -> list["FormView"]:
    """The FormViews of the form that are not hidden, nor in a tab that is not open."""
    found = []

    def visit(node) -> None:
        component = form.components.get(node.name)
        if component is not None and not component._values.get("visible", True):
            return
        if node.type == "FormView":
            found.append(component)
        for i, child in enumerate(node.children):
            if node.type != "TabView" or i == component.selected_index:
                visit(child)

    if form._has_views:
        visit(form._doc.form)
    return found


def fill(form: "Form") -> None:
    """Make the screens chosen in the designer, for what is in sight."""
    for view in views_in_sight(form):
        view._make()
        if view.form is not None:
            fill(view.form)


def sight_changed() -> None:
    """Something moved: the screens that came into sight get their events. The ones inside a form
    wait for the events of that form."""
    now = []

    def visit(form: "Form") -> None:
        now.append(form)
        for view in views_in_sight(form):
            view._make()
            if view.form is not None and form._ready:
                visit(view.form)

    for root in roots:
        visit(root)
    for form in _in_sight:
        if form not in now:
            form._shown, form._ready = None, False
    _in_sight[:] = now
    for form in now:
        if form._shown is None:
            form._shown = object()
            form._opening = asyncio.create_task(_open(form))  # kept while it runs


async def open_root(form: "Form") -> None:
    """The form of the window, or a dialog, is on screen."""
    form._loading = None  # a dialog loads each time
    form._shown = object()
    roots.append(form)
    _in_sight.append(form)
    await _open(form)


def close_root(form: "Form") -> None:
    roots.remove(form)
    sight_changed()


async def _open(form: "Form") -> None:
    shown = form._shown
    if form._loading is None:
        form._loading = asyncio.create_task(_call(form, "on_load"))
    if form._doc.form.events.get("on_close"):
        guard()
    await form._loading
    if form._shown is shown:
        await _call(form, "on_show")
    if form._shown is shown:  # it is still there
        form._ready = True
        sight_changed()


async def _call(form: "Form", event: str) -> None:
    name = form._doc.form.events.get(event)
    method = form.handler(name) if name else None
    if method is not None:
        await dispatch(method, Event(event, None, None), report_error(form._page))


async def press(form: "Form", role: str) -> bool:
    """Click the button with this role or shortcut, in the screens first. False: there is none."""
    for view in views_in_sight(form):
        if view.form is not None and await press(view.form, role):
            return True
    return await form._press(role)


def place(form: "Form", view: "FormView") -> None:
    forget(form)
    _placed.append((weakref.ref(form), weakref.ref(view)))


def forget(form: "Form") -> None:
    _placed[:] = [pair for pair in _placed if pair[0]() not in (None, form)]


def closing(main: "Form") -> list[tuple["Form", Callable]]:
    """Who to ask before the window closes: the screens in sight, the ones the code keeps, and
    the form of the window."""
    if _placed:
        gc.collect()  # a screen that the code did not keep is not asked
    kept = [form for ref, _ in _placed if (form := ref()) is not None and form._loading is not None]
    kept.sort(key=lambda form: form not in _in_sight)
    names = [(form, form._doc.form.events.get("on_close")) for form in (*kept, main)]
    found = [(form, form.handler(name)) for form, name in names if name]
    return [(form, method) for form, method in found if method is not None]


def bring(form: "Form") -> None:
    """Show a screen that did not let the window close."""
    if form is not None and form not in _in_sight:
        view = next((view() for ref, view in _placed if ref() is form), None)
        if view is not None:
            view.form = form


def form_class(owner: "Form", name: str) -> type["Form"]:
    """The class of the form `name`, in the folder of `owner`."""
    file = f"{name}.pydeiform"
    around = owner
    while around is not None:
        if around.__pydeiform__ == file:
            raise ValueError(f"{name} would be inside itself")
        around = around.parent_form
    mine = next(c for c in type(owner).__mro__ if "__pydeiform__" in c.__dict__)
    package = mine.__module__.rpartition(".")[0]
    module = import_module(f"{package}.{name}" if package else name)
    for found in vars(module).values():
        if isinstance(found, type) and found.__module__ == module.__name__:
            if getattr(found, "__pydeiform__", None) == file:
                return found
    raise ImportError(f"{name}.py does not have the class of the form")
