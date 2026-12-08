"""Entry point of a PyDEI application (spec 7.3)."""

import asyncio

import flet as ft

from pydei.core import get_spec

from .events import dispatch, report_error
from .form import Form
from .updates import set_loop


def run(form_class: type[Form]) -> None:
    async def main(page: ft.Page) -> None:
        set_loop(asyncio.get_running_loop())
        form = form_class()
        root = form._doc.form
        spec = get_spec("Form")

        def prop(name: str) -> object:
            return root.props.get(name, spec.prop(name).default)

        page.title = prop("title")
        page.window.width = prop("width")
        page.window.height = prop("height")
        form.page = page
        page.add(*form.controls)
        event = form.load_event()
        method = form.handler(root.events["on_load"]) if event else None
        if method is not None:
            await dispatch(method, event, report_error(page))

    ft.run(main)
