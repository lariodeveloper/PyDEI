import asyncio

import flet as ft
import pytest

from pydei.studio import bottom_panel
from pydei.studio.bottom_panel import BottomPanel


def shown_lines(panel: BottomPanel) -> list[str]:
    return "\n".join(c.value for c in panel._console.controls).split("\n")


def test_flood_uses_few_controls():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    for i in range(20000):
        panel.write("out", str(i))
    assert panel._drain() == (True, False)
    assert len(panel._console.controls) <= 50
    assert shown_lines(panel) == [str(i) for i in range(15000, 20000)]


def test_drain_trims_old_lines_and_keeps_colors():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    for i in range(4000):
        panel.write("out", str(i))
    panel._drain()
    for i in range(4000, 6000):
        panel.write("err", str(i))
    panel.write("exit")
    assert panel._drain() == (True, True)
    assert shown_lines(panel) == [str(i) for i in range(1000, 6000)]
    assert panel._console.controls[0].color is None
    assert panel._console.controls[-1].color == ft.Colors.ERROR


def test_small_writes_extend_the_last_block():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    panel.write("out", "a")
    panel._drain()
    panel.write("out", "b")
    panel._drain()
    assert [c.value for c in panel._console.controls] == ["a\nb"]


def test_flush_loop_survives_errors(monkeypatch):
    calls = []

    def boom():
        calls.append(1)
        raise RuntimeError("boom")

    panel = BottomPanel(on_exit_flushed=boom)
    monkeypatch.setattr(bottom_panel, "_FLUSH_SECONDS", 0.01)

    async def scenario():
        task = asyncio.create_task(panel.flush_loop())
        panel.write("exit")
        await asyncio.sleep(0.05)
        panel.write("exit")
        await asyncio.sleep(0.05)
        assert not task.done()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert len(calls) == 2
