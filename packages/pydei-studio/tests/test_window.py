"""Studio lifecycle shared by the two windows (final review of task 5)."""

import asyncio
from pathlib import Path
from types import SimpleNamespace

from pydei.studio.window import Studio


def _page(log: list, name: str, fail: bool = False):
    async def destroy():
        log.append(name)
        if fail:
            raise RuntimeError("Session closed")

    return SimpleNamespace(window=SimpleNamespace(destroy=destroy))


def test_close_destroys_main_window_even_if_designer_is_gone():
    studio, log = Studio(Path(".")), []
    studio.designer_page = _page(log, "designer", fail=True)
    studio.main_page = _page(log, "main")
    asyncio.run(studio.close())
    assert log == ["designer", "main"]


def test_close_before_ready_releases_the_designer():
    async def scenario():
        studio = Studio(Path("."))
        await studio.close()
        return studio.ready.is_set(), studio.failed

    assert asyncio.run(scenario()) == (True, True)
