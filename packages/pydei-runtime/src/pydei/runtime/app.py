"""Entry point of a PyDEI application (spec 7.3)."""

import asyncio
import contextlib
import os
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path

import flet as ft

from pydei.core import get_spec

from .dialog import Dialog, on_key, set_page
from .events import Event, dispatch, invoke, report_error
from .form import Form
from .renderer import flet_color
from .updates import set_loop


async def bring_to_front(page: ft.Page) -> None:
    """Show the app over the Studio when the Studio runs it (PYDEI_STUDIO=1).

    Shipped apps don't set the variable, so they don't take the focus when they start.
    """
    if os.environ.get("PYDEI_STUDIO") == "1":
        await page.window.to_front()


def report_display_errors(page: ft.Page) -> None:
    """Print what the client could not show, such as a layout that ends up as a grey box."""
    seen = set()  # the same error comes again on each redraw

    def report(e: ft.Event) -> None:
        if e.data not in seen:
            seen.add(e.data)
            print(f"Display error: {e.data}", file=sys.stderr)

    page.on_error = report


def set_up_window(page: ft.Page, props: dict[str, object]) -> None:
    """Apply the Form's properties to the window."""
    values = {p.name: props.get(p.name, p.default) for p in get_spec("Form").props}
    page.title = values["title"]
    page.bgcolor = flet_color(values["bgcolor"])
    for name in ("width", "height", "min_width", "min_height", "resizable"):
        setattr(page.window, name, values[name])
    if values["maximized"]:
        page.window.maximized = True
    assets = os.environ.get("FLET_ASSETS_DIR") or Path(sys.argv[0]).resolve().parent / "assets"
    icon = Path(assets) / "icon.ico"  # the one `flet build` gives to the .exe
    if icon.is_file():
        page.window.icon = str(icon)


def ask_before_closing(page: ft.Page, method: Callable) -> Callable[[], Awaitable[None]]:
    """The window closes unless `method` returns False. After an error it stays open once, so
    that nothing is lost; if closing fails again it closes, so that nobody is stuck.
    Returns what does the same for the code: Flet's own close() does not ask."""
    asking = failed = False

    async def close() -> None:
        nonlocal asking, failed
        if asking:
            return
        asking = True
        try:
            if await invoke(method, Event("on_close", None, None)) is False:
                failed = False
                return
        except Exception as exc:
            report_error(page)(method.__name__, exc)
            if not failed:
                failed = True
                return
        finally:
            asking = False
        with contextlib.suppress(RuntimeError):  # the window is gone before it can answer
            await page.window.destroy()

    async def on_event(e: ft.WindowEvent) -> None:
        if e.type == ft.WindowEventType.CLOSE:
            await close()

    page.window.prevent_close = True
    page.window.on_event = on_event
    return close


def run(form_class: type[Form]) -> None:
    if issubclass(form_class, Dialog):
        name = form_class.__name__
        raise TypeError(f"{name} is a Dialog: run a Form, and open {name} from it with show()")

    # Flet compares the whole page after each event. Here each change is sent when it is made.
    ft.context.disable_auto_update()

    async def main(page: ft.Page) -> None:
        set_loop(asyncio.get_running_loop())
        set_page(page)
        form = form_class()
        root = form._doc.form
        set_up_window(page, root.props)
        form.page = page
        report_display_errors(page)

        async def on_keyboard(e: ft.KeyboardEvent) -> None:
            await on_key(e, form)

        page.on_keyboard_event = on_keyboard
        closing = root.events.get("on_close")
        on_close = form.handler(closing) if closing else None
        if on_close is not None:
            form._close_window = ask_before_closing(page, on_close)
        page.add(*form.controls)
        await bring_to_front(page)
        event = form.load_event()
        method = form.handler(root.events["on_load"]) if event else None
        if method is not None:
            await dispatch(method, event, report_error(page))

    ft.run(main)
