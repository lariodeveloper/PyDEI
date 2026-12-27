"""Run by `test_interface.py`: opens the real Studio, drags a Label to the form with the real mouse
and prints what it measured. Usage: interface_script.py <empty folder>"""

import asyncio
import ctypes
import json
import os
import sys
import time
import traceback
from ctypes import wintypes
from pathlib import Path

from pydei.core import save_form
from pydei.designer import create_form, create_project, ops
from pydei.studio import designer_window, main_window, window
from pydei.studio.canvas_view import CanvasView
from pydei.studio.environment import find_runtime_dir
from pydei.studio.preferences import Preferences
from pydei.studio.state import StudioState

FORMS, ROWS = 20, 20
user32 = ctypes.windll.user32
DOWN, UP = 2, 4  # of the left button, for mouse_event
times: dict[str, float] = {}
views: list[CanvasView] = []


def make_project(folder: Path):
    """Forms with 200 components each."""
    project = create_project(folder / "app", "app", find_runtime_dir())
    state = StudioState(project)
    state.open_form(project.main_form)
    column = state.doc.form.children[0]
    for r in range(ROWS):
        row = ops.add_component(state.doc, "Row", column.id, r)
        for i in range(9):
            kind = ("Label", "TextField", "Button")[i % 3]
            ops.add_component(state.doc, kind, row.id, i)
    save_form(state.doc, project.main_form)
    for n in range(FORMS - 1):
        path = create_form(project.main_form.parent, f"form{n}")
        state.doc.form.name = path.stem
        save_form(state.doc, path)
    return project


async def until(condition, seconds: float) -> None:
    end = time.perf_counter() + seconds
    while not condition():
        if time.perf_counter() > end:
            raise TimeoutError
        await asyncio.sleep(0.02)


def corner(title: str) -> tuple[int, int, float]:
    """Where what Flet draws in a window begins on the screen, and the size of its pixel."""
    found = user32.FindWindowW(None, title)
    point = wintypes.POINT(0, 0)
    user32.ClientToScreen(found, ctypes.byref(point))
    return point.x, point.y, user32.GetDpiForWindow(found) / 96


async def drag(title: str, start: tuple[float, float], end: tuple[float, float]) -> None:
    left, top, scale = corner(title)

    def move(x: float, y: float) -> None:
        user32.SetCursorPos(int(left + x * scale), int(top + y * scale))
        user32.mouse_event(1, 0, 0, 0, 0)

    move(*start)
    await asyncio.sleep(0.3)
    user32.mouse_event(DOWN, 0, 0, 0, 0)
    for n in range(1, 31):
        move(*(a + (b - a) * n / 30 for a, b in zip(start, end, strict=True)))
        await asyncio.sleep(0.03)
    await asyncio.sleep(0.5)
    user32.mouse_event(UP, 0, 0, 0, 0)


async def drive(studio: window.Studio) -> None:
    await until(lambda: studio.designer_built and views and not views[0].fresh, 60)
    times["opened"] = time.perf_counter() - times.pop("chosen")
    page, doc = studio.designer_page, studio.state.doc
    page.window.always_on_top = True
    page.update()
    await asyncio.sleep(2)
    blocks, dragging = [], True

    async def watch() -> None:
        """How long the Studio takes to do anything else."""
        while dragging:
            start = time.perf_counter()
            await asyncio.sleep(0)
            blocks.append(time.perf_counter() - start)
            await asyncio.sleep(0.001)

    watching = asyncio.create_task(watch())
    before = len(list(doc.iter_nodes()))
    page.enable_screenshots = True
    page.update()
    await drag(page.title, (60, 265), (page.window.width / 2 - 80, page.window.height / 2))
    await asyncio.sleep(1.5)
    dragging = False
    await watching
    Path(sys.argv[1], "designer.png").write_bytes(await page.take_screenshot() or b"")
    chosen = ops.find_node(studio.state.doc, studio.state.selected_id)
    print(
        json.dumps(
            {
                "opened": times["opened"],
                "blocked": max(blocks),
                "added": len(list(studio.state.doc.iter_nodes())) - before,
                "selected": chosen.type if chosen else None,
            }
        ),
        flush=True,
    )


async def main() -> None:
    folder = Path(sys.argv[1])
    project = make_project(folder)
    prefs = Preferences(folder / "prefs")
    prefs.set(f"trust:{project.root.resolve()}", "no")
    main_window.Preferences = lambda: prefs  # not the ones of who runs this
    load, init = main_window.load_project, CanvasView.__init__

    def load_project(path):
        times.setdefault("chosen", time.perf_counter())
        return load(path)

    def remember(self, *args):
        init(self, *args)
        views.append(self)

    main_window.load_project, CanvasView.__init__ = load_project, remember
    build = designer_window.main

    async def designer(page, studio) -> None:
        asyncio.create_task(finish(studio))  # noqa: RUF006 - it ends the process
        await build(page, studio)

    designer_window.main = designer
    await window.run_studio(project.root)


async def finish(studio: window.Studio) -> None:
    try:
        await drive(studio)
    except Exception:
        traceback.print_exc()
    finally:
        await studio.close()
        await asyncio.sleep(0.5)
        os._exit(0)


if __name__ == "__main__":
    user32.SetProcessDPIAware()
    asyncio.run(main())
