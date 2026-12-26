"""Screen updates that are safe to request from any thread."""

import asyncio
from collections.abc import Awaitable, Callable

import flet as ft

_loop: asyncio.AbstractEventLoop | None = None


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
    """Update `control` on screen; from a worker thread, marshal the update to the Flet loop."""
    try:
        if control.page is None:
            return
    except RuntimeError:  # not added to a page yet
        return
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if _loop is None or running is _loop:
        control.update()
    else:
        _loop.call_soon_threadsafe(_update_if_open, control)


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
