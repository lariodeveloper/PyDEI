"""The windows of Windows to choose files and folders."""

import asyncio
import re
from collections.abc import Callable, Coroutine, Iterable
from os import PathLike
from pathlib import Path

import flet as ft

from . import dialog, save_window

_NOT_IN_A_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

type Folder = str | PathLike[str] | None


async def _ask(call: Callable[..., Coroutine], *args: object) -> object:
    """With the page of the app, which Flet needs to make a FilePicker."""
    return await asyncio.wrap_future(dialog.app_page().run_task(call, *args))


def _start(folder: Folder) -> str | None:
    """Flet never answers when the folder does not exist."""
    return str(folder) if folder and Path(folder).is_dir() else None


async def _open(title: str, types: Iterable[str], folder: Folder, many: bool) -> list[Path]:
    types = [types] if isinstance(types, str) else types
    extensions = [name.removeprefix("*").removeprefix(".").lower() for name in types]
    kind = ft.FilePickerFileType.CUSTOM if extensions else ft.FilePickerFileType.ANY
    found = await ft.FilePicker().pick_files(
        dialog_title=title or None,
        initial_directory=_start(folder),
        file_type=kind,
        allowed_extensions=extensions or None,
        allow_multiple=many,
    )
    return [Path(file.path) for file in found]


async def _choose_folder(title: str, folder: Folder) -> str | None:
    picker = ft.FilePicker()
    return await picker.get_directory_path(
        dialog_title=title or None, initial_directory=_start(folder)
    )


async def open_file_async(
    title: str = "", types: Iterable[str] = (), folder: Folder = None
) -> Path | None:
    """`open_file` for `async def` methods."""
    found = await _ask(_open, title, types, folder, False)
    return found[0] if found else None


async def open_files_async(
    title: str = "", types: Iterable[str] = (), folder: Folder = None
) -> list[Path]:
    """`open_files` for `async def` methods."""
    return await _ask(_open, title, types, folder, True)


async def save_file_async(name: str = "", title: str = "", folder: Folder = None) -> Path | None:
    """`save_file` for `async def` methods."""
    window = dialog.app_page().title or ""
    name = _NOT_IN_A_NAME.sub("-", name)
    path = await asyncio.to_thread(save_window.ask, title, name, _start(folder), window)
    return Path(path) if path else None


async def choose_folder_async(title: str = "", folder: Folder = None) -> Path | None:
    """`choose_folder` for `async def` methods."""
    path = await _ask(_choose_folder, title, folder)
    return Path(path) if path else None


def open_file(title: str = "", types: Iterable[str] = (), folder: Folder = None) -> Path | None:
    """Ask for a file that exists. None: the user canceled. For `def` methods.

    `types` are the extensions to show, such as `["pdf", "png"]`; `folder`, where to start."""
    return dialog.on_loop(open_file_async, title, types, folder)


def open_files(title: str = "", types: Iterable[str] = (), folder: Folder = None) -> list[Path]:
    """Ask for one or more files. An empty list: the user canceled. For `def` methods."""
    return dialog.on_loop(open_files_async, title, types, folder)


def save_file(name: str = "", title: str = "", folder: Folder = None) -> Path | None:
    """Ask where to save a file. None: the user canceled. For `def` methods.

    `name` is the one suggested, such as `"bill.pdf"`. Your code writes the file."""
    return dialog.on_loop(save_file_async, name, title, folder)


def choose_folder(title: str = "", folder: Folder = None) -> Path | None:
    """Ask for a folder. None: the user canceled. For `def` methods."""
    return dialog.on_loop(choose_folder_async, title, folder)
