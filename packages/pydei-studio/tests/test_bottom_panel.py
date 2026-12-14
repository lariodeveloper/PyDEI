import asyncio

import flet as ft
import pytest

from pydei.studio import bottom_panel
from pydei.studio.bottom_panel import BottomPanel
from pydei.studio.problems import Problem
from pydei.studio.strings import TEXT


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


# Problems tab (spec 2026-12-13-diagnostics)


def _texts_of(control) -> list[str]:
    found, todo = [], [control]
    while todo:
        c = todo.pop()
        if isinstance(c, ft.Text):
            found.append(c.value)
        for name in ("content", "controls"):
            child = getattr(c, name, None)
            if isinstance(child, list):
                todo.extend(child)
            elif child is not None:
                todo.append(child)
    return found


def _p(tmp_path, name, line, severity=1):
    return Problem(tmp_path / name, line, 0, line, 1, severity, f"msg {name}")


def test_problems_tab_lists_and_counts(tmp_path):
    panel = BottomPanel(on_exit_flushed=lambda: None)

    async def on_open(problem): ...

    panel.show_problems([_p(tmp_path, "a.py", 2), _p(tmp_path, "b.py", 0, 2)], tmp_path, on_open)
    assert panel._problems_tab.label == "Problems (2)"
    assert len(panel._problems.controls) == 2
    assert "a.py:3" in _texts_of(panel._problems.controls[0])


def test_problems_tab_empty(tmp_path):
    panel = BottomPanel(on_exit_flushed=lambda: None)

    async def on_open(problem): ...

    panel.show_problems([], tmp_path, on_open)
    assert panel._problems_tab.label == TEXT["problems"]
    assert TEXT["no_problems"] in _texts_of(panel._problems)


def test_problem_click_reveals(tmp_path):
    panel = BottomPanel(on_exit_flushed=lambda: None)
    opened: list = []

    async def on_open(problem):
        opened.append(problem)

    problem = _p(tmp_path, "a.py", 2)
    panel.show_problems([problem], tmp_path, on_open)
    asyncio.run(panel._problems.controls[0].on_click(None))
    assert opened == [problem]
