import asyncio
from pathlib import Path
from types import SimpleNamespace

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


def _console_text(panel):
    return "\n".join(c.value or "".join(s.text for s in c.spans) for c in panel._console.controls)


def test_traceback_lines_are_links():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    went = []

    async def on_link(path, line):
        went.append((path, line))

    panel.on_link = on_link
    lines = ["Traceback:", '  File "src/main.py", line 6, in <module>', "    run()"]
    for line in lines:
        panel.write("err", line)
    panel._drain()
    panel.write("err", "ValueError: x")
    panel._drain()
    assert _console_text(panel) == "\n".join([*lines, "ValueError: x"])
    links = [s for s in panel._console.controls[0].spans if s.on_click]
    assert [s.text for s in links] == ['File "src/main.py", line 6']
    asyncio.run(links[0].on_click(None))
    assert went == [(Path("src/main.py"), 6)]
    assert list(panel.lines_from_last())[:2] == ["ValueError: x", "    run()"]


def test_block_that_loses_its_link_is_plain_again():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    panel.write("out", 'File "a.py", line 1')
    panel.write("out", "after")
    panel._drain()
    assert panel._console.controls[0].spans
    for i in range(4999):
        panel.write("err", str(i))
    panel._drain()
    assert panel._console.controls[0].value == "after" and not panel._console.controls[0].spans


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


def test_problems_tab_draws_only_the_first_ones(tmp_path):
    panel = BottomPanel(on_exit_flushed=lambda: None)

    async def on_open(problem): ...

    panel.show_problems([_p(tmp_path, "a.py", n) for n in range(503)], tmp_path, on_open)
    assert panel._problems_tab.label == "Problems (503)"
    assert len(panel._problems.controls) == 501
    assert "And 3 more" in _texts_of(panel._problems.controls[-1])[0]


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


def test_starts_collapsed_and_keeps_its_height():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    assert panel.control.height is None
    panel.set_height(300)
    assert panel.control.height is None  # still collapsed
    panel.expand()
    assert panel.control.height == 300


def _at(y):
    return SimpleNamespace(global_position=SimpleNamespace(y=y))


def test_dragging_the_border_resizes_within_limits():
    saved: list = []

    async def on_resized(height):
        saved.append(height)

    panel = BottomPanel(on_exit_flushed=lambda: None)
    panel.limit = lambda: 400
    panel.on_resized = on_resized
    panel.expand()
    before = panel.control.height
    # Flet drops updates (drag_interval): only the pointer position is reliable, not the deltas.
    panel._on_drag_start(_at(500))
    panel._on_drag(_at(450))
    assert panel.control.height == before + 50
    panel._on_drag(_at(-1000))
    assert panel.control.height == 400
    panel._on_drag(_at(2000))
    assert panel.control.height == 80
    asyncio.run(panel._on_drag_end(None))
    assert saved == [80]


def test_show_tab_opens_the_panel_there():
    panel = BottomPanel(lambda: None)
    panel.show_tab(2)
    assert panel.control.content.selected_index == panel.tab == 2
    assert panel._view.visible and not panel._clear.visible  # nothing to clear there
    panel.show_tab(0)
    assert panel.tab == 0 and panel._clear.visible


def test_copy_all_takes_every_line():
    copied = []

    async def copy(text):
        copied.append(text)

    panel = BottomPanel(lambda: None)
    panel.on_copy = copy
    asyncio.run(panel.copy_all())
    assert copied == []  # nothing to copy: the clipboard keeps what it has
    for i in range(250):
        panel.write("out" if i % 2 else "err", f"line {i}")
    panel._drain()
    asyncio.run(panel.copy_all())
    assert copied == ["\n".join(f"line {i}" for i in range(250))]


def test_kinds_have_their_colours():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    for kind in ("out", "err", "warn", "ok"):
        panel.write(kind, kind)
    panel._drain()
    assert [c.color for c in panel._console.controls] == [
        None,
        ft.Colors.ERROR,
        ft.Colors.SECONDARY_FIXED,
        ft.Colors.TERTIARY_FIXED,
    ]


def test_colour_codes_are_drawn_and_not_copied():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    copied = []

    async def on_copy(text):
        copied.append(text)

    panel.on_copy = on_copy
    panel.write("out", "\x1b[1m\x1b[31mtests\\test_a.py\x1b[0m:8: in test_a")
    panel.write("out", "\x1b[32mok\x1b[0m")
    panel._drain()
    spans = panel._console.controls[0].spans
    assert [(s.text, s.style and s.style.color, bool(s.on_click)) for s in spans] == [
        ("tests\\test_a.py", ft.Colors.ERROR, True),
        (":8", None, True),
        (": in test_a\n", None, False),
        ("ok", ft.Colors.TERTIARY_FIXED, False),
    ]
    assert spans[0].style.weight == ft.FontWeight.BOLD
    asyncio.run(panel.copy_all())
    assert copied == ["tests\\test_a.py:8: in test_a\nok"]
    assert list(panel.lines_from_last()) == ["ok", "tests\\test_a.py:8: in test_a"]


def test_a_colour_left_open_ends_with_its_line():
    panel = BottomPanel(on_exit_flushed=lambda: None)
    panel.write("out", "\x1b[31mred")
    panel.write("out", "plain")
    panel._drain()
    spans = panel._console.controls[0].spans
    assert [(s.text, s.style and s.style.color) for s in spans] == [
        ("red", ft.Colors.ERROR),
        ("\nplain", None),
    ]
