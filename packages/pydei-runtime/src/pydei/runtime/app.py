"""Entry point of a PyDEI application (spec 7.3)."""

import asyncio
import os
import sys

import flet as ft

from pydei.core import get_spec

from .events import dispatch, report_error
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


def run(form_class: type[Form]) -> None:
    async def main(page: ft.Page) -> None:
        set_loop(asyncio.get_running_loop())
        form = form_class()
        root = form._doc.form
        set_up_window(page, root.props)
        form.page = page
        report_display_errors(page)
        page.add(*form.controls)
        await bring_to_front(page)
        event = form.load_event()
        method = form.handler(root.events["on_load"]) if event else None
        if method is not None:
            await dispatch(method, event, report_error(page))

    ft.run(main)
