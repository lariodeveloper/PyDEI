"""Event objects and dispatch of sync/async event methods (spec 7.4)."""

import asyncio
import inspect
import sys
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

import flet as ft

from .updates import show_reached

if TYPE_CHECKING:
    from .components import Component


@dataclass
class Event:
    name: str
    sender: "Component | None"
    data: object | None


async def invoke(method: Callable, event: Event) -> object:
    with show_reached():
        if inspect.iscoroutinefunction(method):
            return await method(event)
        return await asyncio.to_thread(method, event)


async def dispatch(
    method: Callable, event: Event, on_error: Callable[[str, BaseException], None]
) -> bool:
    """`async def` runs on the Flet loop; plain `def` runs in a worker thread. False: it failed."""
    try:
        await invoke(method, event)
    except Exception as exc:
        on_error(method.__name__, exc)
        return False
    return True


def report_error(page: ft.Page | None) -> Callable[[str, BaseException], None]:
    def report(name: str, exc: BaseException) -> None:
        traceback.print_exception(exc, file=sys.stderr)
        if page is not None:
            page.show_dialog(ft.SnackBar(ft.Text(f"Error in {name}: {exc}")))

    return report
