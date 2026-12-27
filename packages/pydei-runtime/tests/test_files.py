"""The windows to choose files and folders (spec 2026-12-27-file-dialogs)."""

import asyncio
import ctypes
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.runtime import (
    choose_folder,
    choose_folder_async,
    dialog,
    open_file,
    open_file_async,
    open_files_async,
    save_file_async,
    save_window,
    updates,
)


@pytest.fixture
def asked(monkeypatch):
    """What the windows were asked, and in `answer` what they give back."""
    asked = SimpleNamespace(answer=None, calls=[])

    async def ask(self, **values):
        asked.calls.append(values)
        return asked.answer

    for name in ("pick_files", "get_directory_path"):
        monkeypatch.setattr(ft.FilePicker, name, ask)

    def run_task(call, *args):
        return asyncio.run_coroutine_threadsafe(call(*args), asyncio.get_running_loop())

    page = SimpleNamespace(run_task=run_task, title="Bills")
    monkeypatch.setattr(dialog, "_page", page)
    return asked


def picked(*paths):
    return [ft.FilePickerFile(id=i, name="x", size=1, path=p) for i, p in enumerate(paths)]


def test_open_a_file(asked, tmp_path):
    asked.answer = picked("C:/bills/a.pdf")
    call = open_file_async("Attach", types=[".PDF", "png"], folder=str(tmp_path))
    assert asyncio.run(call) == Path("C:/bills/a.pdf")
    [values] = asked.calls
    assert values["dialog_title"] == "Attach" and values["initial_directory"] == str(tmp_path)
    assert values["file_type"] == ft.FilePickerFileType.CUSTOM
    assert values["allowed_extensions"] == ["pdf", "png"] and not values["allow_multiple"]
    asked.answer = []
    assert asyncio.run(open_file_async(types="pdf", folder=tmp_path / "no such")) is None
    values = asked.calls[-1]
    assert values["allowed_extensions"] == ["pdf"]
    assert values["dialog_title"] is None  # the one of Windows
    assert values["initial_directory"] is None  # Flet never answers with one that is not there


def test_open_files(asked):
    asked.answer = picked("a.pdf", "b.pdf")
    assert asyncio.run(open_files_async()) == [Path("a.pdf"), Path("b.pdf")]
    assert asked.calls[0]["allow_multiple"]
    assert asked.calls[0]["file_type"] == ft.FilePickerFileType.ANY
    asked.answer = []
    assert asyncio.run(open_files_async()) == []


def test_choose_a_folder(asked):
    asked.answer = "C:/bills"
    assert asyncio.run(choose_folder_async("Backup")) == Path("C:/bills")
    asked.answer = None
    assert asyncio.run(choose_folder_async()) is None


def test_save_a_file(asked, monkeypatch, tmp_path):
    calls = []
    answers = ["C:/bills/b.pdf", None]
    monkeypatch.setattr(save_window, "ask", lambda *args: calls.append(args) or answers.pop(0))
    call = save_file_async("Bill 12/2026.pdf", title="Save", folder=tmp_path)
    assert asyncio.run(call) == Path("C:/bills/b.pdf")
    assert calls == [("Save", "Bill 12-2026.pdf", str(tmp_path), "Bills")]
    assert asyncio.run(save_file_async()) is None


def test_in_a_worker_thread(asked):
    async def main():
        updates.set_loop(asyncio.get_running_loop())
        assert await asyncio.to_thread(open_file) is None
        assert await asyncio.to_thread(choose_folder) is None
        with pytest.raises(RuntimeError, match=r"await \.\.\.open_file_async\(\)"):
            open_file()

    asked.answer = []
    try:
        asyncio.run(main())
    finally:
        updates.set_loop(None)


def test_without_an_app(monkeypatch):
    monkeypatch.setattr(dialog, "_page", None)
    for call in (open_file_async, open_files_async, save_file_async, choose_folder_async):
        with pytest.raises(RuntimeError, match="only while an app is running"):
            asyncio.run(call())


def test_the_save_window(monkeypatch):
    """What Windows gets. The window itself does not open here."""
    seen = {}

    def show(request):
        r = request._obj
        seen.update(name=r.file, ext=r.extension, title=r.title, folder=r.folder, flags=r.flags)
        seen["filters"] = seen_filter(r)
        return seen["answer"]

    def seen_filter(r):
        parts, at = [], ctypes.c_void_p.from_buffer(r, type(r).filters.offset).value
        while text := ctypes.wstring_at(at):
            parts.append(text)
            at += 2 * (len(text) + 1)
        return parts

    monkeypatch.setattr(save_window, "_show", show)
    monkeypatch.setattr(save_window, "_error", lambda: seen["error"])
    seen |= {"answer": 1, "error": 0}
    assert save_window.ask("Save", "bill.pdf", "C:/bills", "no such window") == "bill.pdf"
    assert seen["filters"] == ["PDF (*.pdf)", "*.pdf", "*.*", "*.*"] and seen["ext"] == "pdf"
    assert seen["flags"] & 0x2  # it asks before replacing a file
    seen["answer"] = 0
    assert save_window.ask("", "", None, "no such window") is None  # Cancel
    assert seen["filters"] == ["*.*", "*.*"] and seen["ext"] is None and seen["title"] is None
    seen["error"] = 0x3002
    with pytest.raises(OSError, match="0x3002"):
        save_window.ask("", "bill.pdf", None, "no such window")
