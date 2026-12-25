import asyncio
from types import SimpleNamespace

from pydei.runtime.app import bring_to_front, report_display_errors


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
