"""EditorArea flows with a fake Monaco bridge (spec 2026-12-13-tabbed-editor)."""

import asyncio
from types import SimpleNamespace

import flet as ft

from pydei.studio import editor_area
from pydei.studio.editor_area import EditorArea


class FakeEditor:
    def __init__(self) -> None:
        self.docs: dict[str, str] = {}

    async def open_document(self, uri, text, language, read_only=False):
        self.docs[uri] = text

    async def replace_text(self, uri, text):
        self.docs[uri] = text

    async def get_text(self, uri):
        return self.docs.get(uri)

    async def mark_saved(self, uri): ...
    async def show_document(self, uri): ...
    async def close_document(self, uri):
        self.docs.pop(uri, None)


def _area() -> tuple[EditorArea, list]:
    shown: list = []
    page = SimpleNamespace(
        theme_mode=ft.ThemeMode.LIGHT, platform_brightness=None, show_dialog=shown.append
    )
    area = EditorArea(page)
    area.editor = FakeEditor()
    return area, shown


def test_save_after_failed_reload_still_asks(tmp_path, monkeypatch):
    """Review Important 1: a failed reload must not make a later save overwrite silently."""
    asked: list = []

    async def choose(page, title, message, options):
        asked.append(title)
        return 2  # Cancel

    monkeypatch.setattr(editor_area, "choose", choose)
    path = tmp_path / "a.py"
    path.write_text("x = 1\n", encoding="utf-8", newline="\n")

    async def flow():
        area, shown = _area()
        await area.open(path)
        path.write_bytes(b"caf\xe9 = 1\n" * 3)  # now Latin-1, different size
        await area.check_disk()
        assert shown  # the user saw why it could not reload
        area.tabs.set_dirty(path, True)
        assert await area.save() is False
        return asked

    assert asyncio.run(flow())
    assert path.read_bytes() == b"caf\xe9 = 1\n" * 3


def test_save_all_does_not_recreate_clean_deleted_tab(tmp_path):
    """Review Important 2: Run/close must not bring back a file deleted outside the Studio."""
    path = tmp_path / "a.py"
    path.write_text("x = 1\n", encoding="utf-8", newline="\n")

    async def flow():
        area, _ = _area()
        await area.open(path)
        path.unlink()
        await area.check_disk()
        assert area.tabs.active.deleted
        return await area.save_all()

    assert asyncio.run(flow()) is True
    assert not path.exists()


def test_form_file_opens_read_only(tmp_path):
    """Review (task 7) Important 1: a search hit in a .pydeiform must not open it for editing."""
    path = tmp_path / "main.pydeiform"
    path.write_text("{}\n", encoding="utf-8", newline="\n")

    async def flow():
        area, _ = _area()
        await area.open(path)
        return area.tabs.active.read_only

    assert asyncio.run(flow()) is True
