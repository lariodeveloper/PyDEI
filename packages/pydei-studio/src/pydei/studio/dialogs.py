"""Dialogs and messages shared by the Studio panels."""

import asyncio
from pathlib import Path

import flet as ft

from .strings import TEXT
from .theme import CODE_FONT


def show_message(page: ft.Page, message: str) -> None:
    page.show_dialog(ft.SnackBar(ft.Text(message)))


async def ask(
    page: ft.Page, title: str, message: str, yes: str = TEXT["yes"], no: str = TEXT["no"]
) -> bool:
    """Two-button question; True for the first (`yes`) button."""
    future: asyncio.Future[bool] = asyncio.get_running_loop().create_future()

    def answer(value: bool):
        def handler(e: ft.Event) -> None:
            page.pop_dialog()
            if not future.done():
                future.set_result(value)

        return handler

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=ft.Text(message),
            actions=[
                ft.TextButton(yes, on_click=answer(True)),
                ft.TextButton(no, on_click=answer(False)),
            ],
        )
    )
    return await future


async def choose(
    page: ft.Page, title: str, message: str | ft.Control, options: list[str]
) -> int | None:
    """One button per option, in order; returns the index chosen (None if dismissed)."""
    future: asyncio.Future[int | None] = asyncio.get_running_loop().create_future()

    def answer(value: int | None):
        def handler(e: ft.Event) -> None:
            page.pop_dialog()
            if not future.done():
                future.set_result(value)

        return handler

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=ft.Text(message) if isinstance(message, str) else message,
            actions=[ft.TextButton(text, on_click=answer(i)) for i, text in enumerate(options)],
        )
    )
    return await future


async def ask_text(
    page: ft.Page, title: str, label: str, value: str = "", ok: str = TEXT["create"]
) -> str | None:
    """Ask for a line of text; None if cancelled, also with Esc. A file name to change comes
    selected up to its extension."""
    future: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()
    selection = ft.TextSelection(0, len(Path(value).stem)) if value else None
    field = ft.TextField(label=label, value=value, autofocus=True, selection=selection)

    def on_dismiss(e: ft.Event) -> None:  # after the buttons too
        if not future.done():
            future.set_result(None)

    def finish(value: str | None) -> None:
        page.pop_dialog()
        if not future.done():
            future.set_result(value)

    field.on_submit = lambda e: finish(field.value.strip())
    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(title),
            content=field,
            on_dismiss=on_dismiss,
            actions=[
                ft.TextButton(ok, on_click=lambda e: finish(field.value.strip())),
                ft.TextButton(TEXT["cancel"], on_click=lambda e: finish(None)),
            ],
        )
    )
    return await future


def show_text(page: ft.Page, title: str, text: str) -> None:
    """A long text to read, select and copy."""
    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(title),
            content=ft.Container(
                ft.Column(
                    [ft.Text(text, selectable=True, size=12, font_family=CODE_FONT)],
                    scroll=ft.ScrollMode.AUTO,
                ),
                width=700,
                height=400,
            ),
            actions=[ft.TextButton(TEXT["close"], on_click=lambda e: page.pop_dialog())],
        )
    )


async def show_error(
    page: ft.Page, title: str, message: str, icon: ft.Control | None = None
) -> None:
    future: asyncio.Future[None] = asyncio.get_running_loop().create_future()

    def close(e: ft.Event) -> None:
        page.pop_dialog()
        if not future.done():
            future.set_result(None)

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            icon=icon,
            title=ft.Text(title),
            content=ft.Text(message, selectable=True),
            actions=[ft.TextButton(TEXT["ok"], on_click=close)],
        )
    )
    await future
