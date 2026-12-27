import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.runtime import Form
from pydei.runtime.app import (
    ask_before_closing,
    bring_to_front,
    report_display_errors,
    set_up_window,
)


class FakeWindow:
    def __init__(self) -> None:
        self.calls = 0

    async def to_front(self) -> None:
        self.calls += 1


class FakePage:
    def __init__(self) -> None:
        self.window = FakeWindow()


def test_to_front_under_studio(monkeypatch):
    monkeypatch.setenv("PYDEI_STUDIO", "1")
    page = FakePage()
    asyncio.run(bring_to_front(page))
    assert page.window.calls == 1


def test_no_to_front_outside_studio(monkeypatch):
    monkeypatch.delenv("PYDEI_STUDIO", raising=False)
    page = FakePage()
    asyncio.run(bring_to_front(page))
    assert page.window.calls == 0


def test_display_errors_are_printed_once(capsys):
    page = FakePage()
    report_display_errors(page)
    for text in ("bad layout", "bad layout", "no image"):
        page.on_error(SimpleNamespace(data=text))
    assert capsys.readouterr().err == "Display error: bad layout\nDisplay error: no image\n"


def test_window_properties():
    page = SimpleNamespace(window=SimpleNamespace(maximized=None))
    set_up_window(page, {"title": "T", "bgcolor": "surface", "min_width": 300})
    window = page.window
    assert (page.title, page.bgcolor) == ("T", "surface")
    assert (window.width, window.height, window.min_width, window.min_height) == (
        800,
        600,
        300,
        None,
    )
    assert window.resizable is True and window.maximized is None  # False would restore it
    set_up_window(page, {"maximized": True, "resizable": False})
    assert window.maximized is True and window.resizable is False


class ClosingPage:
    """A window whose X can be clicked."""

    def __init__(self, method) -> None:
        self.window = SimpleNamespace(destroy=self.destroy)
        self.destroyed, self.dialogs = 0, []
        self.show_dialog = self.dialogs.append
        self.close = ask_before_closing(self, lambda: [(None, method)])

    async def destroy(self) -> None:
        self.destroyed += 1

    async def click(self, kind=ft.WindowEventType.CLOSE) -> None:
        await self.window.on_event(SimpleNamespace(type=kind))


@pytest.mark.parametrize("is_async", [True, False])
def test_on_close_keeps_the_window_only_with_false(is_async):
    answers = [False, None]

    def method(event):
        assert event.name == "on_close"
        return answers.pop(0)

    async def async_method(event):
        return method(event)

    async def main():
        page = ClosingPage(async_method if is_async else method)
        assert page.window.prevent_close
        await page.click(ft.WindowEventType.FOCUS)
        await page.click()
        assert (page.destroyed, len(answers)) == (0, 1)
        await page.click()
        assert (page.destroyed, answers) == (1, [])

    asyncio.run(main())


def test_an_error_in_on_close_keeps_the_window_once(capsys):
    def method(event):
        raise ValueError("no disk")

    async def main():
        page = ClosingPage(method)
        await page.click()
        assert (page.destroyed, len(page.dialogs)) == (0, 1)
        await page.click()
        assert page.destroyed == 1

    asyncio.run(main())
    assert "no disk" in capsys.readouterr().err


def test_on_close_is_not_asked_twice_at_once():
    calls = []

    async def main():
        answer = asyncio.Event()

        async def method(event):
            calls.append(event)
            await answer.wait()

        page = ClosingPage(method)
        first = asyncio.create_task(page.click())
        await asyncio.sleep(0)
        await page.click()
        assert (len(calls), page.destroyed) == (1, 0)
        answer.set()
        await first
        assert page.destroyed == 1

    asyncio.run(main())


def test_close_is_like_the_x_of_the_window():
    closed = []

    class Page:
        window = SimpleNamespace(close=lambda: None)

        def run_task(self, call):
            closed.append(call)

    form = Form.__new__(Form)
    form._page = None
    form.close()  # not on screen yet
    assert closed == []
    form._page = Page()
    form.close()
    form._close_window = print
    form.close()
    assert closed == [Page.window.close, print]


def test_closing_from_the_code_asks_too():
    answers = [False, None]

    async def main():
        page = ClosingPage(lambda event: answers.pop(0))
        await page.close()
        assert page.destroyed == 0
        await page.close()
        assert page.destroyed == 1

    asyncio.run(main())


def test_the_window_has_the_icon_of_the_app(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.argv", [str(tmp_path / "main.py")])
    monkeypatch.delenv("FLET_ASSETS_DIR", raising=False)
    page = SimpleNamespace(window=SimpleNamespace(icon=None))
    set_up_window(page, {})
    assert page.window.icon is None
    icon = tmp_path / "assets" / "icon.ico"
    icon.parent.mkdir()
    icon.touch()
    set_up_window(page, {})
    assert page.window.icon == str(icon)
    other = tmp_path / "other"  # where a packaged app has them
    other.mkdir()
    (other / "icon.ico").touch()
    monkeypatch.setenv("FLET_ASSETS_DIR", str(other))
    set_up_window(page, {})
    assert page.window.icon == str(other / "icon.ico")
