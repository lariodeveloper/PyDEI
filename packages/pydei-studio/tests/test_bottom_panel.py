import asyncio

import pytest

from pydei.studio import bottom_panel
from pydei.studio.bottom_panel import BottomPanel


def test_flood_builds_only_the_kept_lines(monkeypatch):
    created = []
    real_line = bottom_panel._line
    monkeypatch.setattr(bottom_panel, "_line", lambda k, t: created.append(t) or real_line(k, t))
    panel = BottomPanel(on_exit_flushed=lambda: None)
    for i in range(20000):
        panel.write("out", str(i))
    added, exited = panel._drain()
    assert (added, exited) == (True, False)
    assert len(created) == 5000
    controls = panel._console.controls
    assert len(controls) == 5000
    assert controls[0].value == "15000"
    assert controls[-1].value == "19999"


def test_drain_trims_old_controls():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    for i in range(4000):
        panel.write("out", str(i))
    panel._drain()
    for i in range(4000, 6000):
        panel.write("err", str(i))
    panel.write("exit")
    assert panel._drain() == (True, True)
    assert [c.value for c in panel._console.controls[:1]] == ["1000"]
    assert len(panel._console.controls) == 5000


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
