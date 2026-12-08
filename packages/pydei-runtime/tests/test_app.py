import asyncio

from pydei.runtime.app import bring_to_front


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
