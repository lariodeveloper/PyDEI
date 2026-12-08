"""Screen updates that are safe to request from any thread."""

import asyncio

import flet as ft

_loop: asyncio.AbstractEventLoop | None = None


def set_loop(loop: asyncio.AbstractEventLoop | None) -> None:
    global _loop
    _loop = loop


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
        _loop.call_soon_threadsafe(control.update)
