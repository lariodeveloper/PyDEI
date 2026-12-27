"""Screen updates that are safe to request from any thread."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock

import flet as ft

_loop: asyncio.AbstractEventLoop | None = None
_waiting: dict[int, ft.Control] = {}  # changed in worker threads, to update once each
_waiting_lock = Lock()
_reached: ContextVar[dict[int, ft.Control] | None] = ContextVar("reached", default=None)


def set_loop(loop: asyncio.AbstractEventLoop | None) -> None:
    global _loop
    _loop = loop


def app_loop() -> asyncio.AbstractEventLoop | None:
    return _loop


def call_on_loop(call: Callable[..., None], *args: object) -> None:
    """Call it now, or soon on the Flet loop when this is a worker thread."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        if _loop is not None:
            _loop.call_soon_threadsafe(call, *args)
            return
    call(*args)


def is_enabled(control: ft.Control | None) -> bool:
    """Whether the user can use it: neither it nor a container of it is hidden or disabled."""
    while control is not None:
        if not getattr(control, "visible", True) or getattr(control, "disabled", False):
            return False
        control = control.parent
    return True


def request_update(control: ft.Control) -> None:
    """Update `control` on screen soon, from any thread. What changes together goes together."""
    try:
        if control.page is None:
            return
    except RuntimeError:  # not added to a page yet
        return
    if _loop is None:
        control.update()
        return
    with _waiting_lock:
        first = not _waiting
        _waiting[id(control)] = control
    if first:
        call = _loop.call_soon if _on_loop() else _loop.call_soon_threadsafe
        call(_update_waiting)


def _on_loop() -> bool:
    try:
        return asyncio.get_running_loop() is _loop
    except RuntimeError:
        return False


def _update_waiting() -> None:
    with _waiting_lock:
        controls = list(_waiting.values())
        _waiting.clear()
    for control in controls:
        _update_if_open(control)


def flush() -> None:
    """Send now what was changed: what is asked of a control comes after it."""
    if _on_loop():
        _update_waiting()


def reach(control: ft.Control) -> None:
    """The user's code took this Flet control, and may change it with no notice."""
    flush()
    reached = _reached.get()
    if reached is not None:
        reached[id(control)] = control


@contextmanager
def show_reached() -> Iterator[None]:
    """Update, at the end, the Flet controls that the user's code took."""
    token = _reached.set(reached := {})
    try:
        yield
    finally:
        _reached.reset(token)
        for control in reached.values():
            request_update(control)


def run_on_page(control: ft.Control, call: Callable[[], Awaitable[None]]) -> None:
    """Run it on the Flet loop, if the control is on screen."""
    try:
        control.page.run_task(call)
    except RuntimeError:  # not added to a page yet
        pass


def _update_if_open(control: ft.Control) -> None:
    # A sync handler can finish after the window closed; there is no screen left to update.
    try:
        control.update()
    except RuntimeError:
        pass
