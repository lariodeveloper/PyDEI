"""Debugging from the main window (RF-018): what the buttons do and what the user sees."""

import asyncio
from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest

from pydei.studio import debug_controls
from pydei.studio.breakpoints import Breakpoints
from pydei.studio.debug_controls import DebugControls
from pydei.studio.debugger import DebuggerError, Stop
from pydei.studio.preferences import Preferences


class FakeDebugger:
    def __init__(self):
        self.stopped = None
        self.calls: list = []
        self.error = None

    def set_exceptions(self, filters):
        self.exceptions = filters

    def start(self, breakpoints, exceptions):
        self.exceptions = exceptions
        self.calls.append(("start", dict(breakpoints)))

    def set_breakpoints(self, path, lines):
        self.calls.append((path.name, lines))

    def __getattr__(self, name):  # resume, pause, step_*
        def command():
            self.calls.append(name)
            future = Future()
            if self.error:
                future.set_exception(DebuggerError(self.error))
            else:
                future.set_result({})
            return future

        return command


class FakePanel:
    def __init__(self):
        self.errors = SimpleNamespace(value=True)
        self.calls: list = []

    async def show(self, thread_id):
        self.calls.append(thread_id)

    def clear(self):
        self.calls.append("clear")


class FakeEditor:
    def __init__(self, root):
        self.breakpoints = Breakpoints(root)
        self.on_breakpoints = lambda: None
        self.tabs = SimpleNamespace(tabs=[], find=self._find)
        self.opened: list[Path] = []
        self.missing = False
        self.line = None
        self.said: list[str] = []
        self.revealed: list = []
        self.while_opening = lambda: None
        self.editor = self

    def _find(self, path):
        if path in self.opened and not self.missing:
            return SimpleNamespace(path=path)
        return None

    async def open(self, path):
        self.opened.append(path)
        self.while_opening()

    async def reveal(self, uri, line, column, length):
        self.revealed.append((uri, line))

    async def set_current_line(self, uri, line=0, message=None):
        self.message = message
        self.line = (uri, line) if uri else None

    async def announce(self, text):
        self.said.append(text)

    async def breakpoints_landed(self, path, lines):
        self.breakpoints.set(path, lines)
        self.on_breakpoints()


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(debug_controls, "RESUME_DELAY", 0.02)
    fronts: list = []

    async def to_front():
        fronts.append("front")

    monkeypatch.setattr(debug_controls, "allow_foreground", lambda: fronts.append("allow"))
    page = SimpleNamespace(window=SimpleNamespace(to_front=to_front))
    page.run_task = lambda f, *args: asyncio.get_running_loop().create_task(f(*args))
    runner = SimpleNamespace(running=False, debug_port=None)
    runner.is_running = lambda: runner.running
    editor = FakeEditor(tmp_path)
    tabs: list[int] = []
    bottom = SimpleNamespace(show_tab=tabs.append)
    prefs = Preferences(tmp_path / "prefs")
    studio = SimpleNamespace(closing=False, bottom=bottom, prefs=prefs)
    controls = DebugControls(studio, page, editor, runner, lambda: None)
    controls.debugger = FakeDebugger()
    controls.panel = FakePanel()
    editor.on_breakpoints = controls.sync_breakpoints
    path = tmp_path / "a.py"
    return SimpleNamespace(
        controls=controls,
        editor=editor,
        runner=runner,
        fronts=fronts,
        path=path,
        page=page,
        tabs=tabs,
    )


def _debugging(app):
    app.runner.running, app.runner.debug_port = True, 5000


async def _stop_at(app, line=3, path=None):
    stop = Stop("breakpoint", "", 1, path or app.path, line)
    app.controls.debugger.stopped = stop
    app.controls.on_stopped(stop)
    await asyncio.sleep(0.01)


async def _resume(app):
    app.controls.debugger.stopped = None
    app.controls.on_resumed()
    await asyncio.sleep(0.05)


def _enabled(controls):
    """The visible, enabled buttons: "" when they are all hidden."""
    controls.refresh()
    if not controls.buttons.visible:
        return ""
    named = {
        "pause": controls.pause_button,
        "continue": controls.continue_button,
        **dict(zip(("over", "into", "out"), controls.step_buttons, strict=True)),
    }
    return " ".join(k for k, b in named.items() if b.visible is not False and not b.disabled)


def test_buttons_and_status_follow_the_app(app):
    async def flow():
        c = app.controls
        assert (_enabled(c), c.status()) == ("", "Running")
        assert c.pause_button.disabled and c.continue_button.disabled  # their keys do nothing
        app.runner.running = True  # a plain run
        assert (_enabled(c), c.status()) == ("", "Running")
        _debugging(app)
        assert (_enabled(c), c.status()) == ("pause", "Debugging")
        await _stop_at(app)
        assert _enabled(c) == "continue over into out"
        assert c.status().startswith("Paused at a.py:3")
        await _resume(app)
        assert (_enabled(c), c.status()) == ("pause", "Debugging")
        app.runner.running = False
        assert _enabled(c) == ""

    asyncio.run(flow())


def test_stop_shows_the_line_and_resume_clears_it(app):
    async def flow():
        _debugging(app)
        await _stop_at(app, 3)
        uri = app.path.as_uri()
        assert app.editor.line == (uri, 3) and app.editor.revealed == [(uri, 3)]
        assert app.editor.said == ["Paused at a.py:3"]
        assert app.fronts == ["allow", "front"]  # without the first, Windows ignores it
        await _resume(app)
        assert app.editor.line is None

    asyncio.run(flow())


def test_a_step_does_not_blink(app):
    async def flow():
        _debugging(app)
        await _stop_at(app, 3)
        app.controls.debugger.stopped = None
        app.controls.on_resumed()
        assert app.editor.line == (app.path.as_uri(), 3)
        await _stop_at(app, 4)
        await asyncio.sleep(0.05)  # the late resume must not clear the new line
        assert app.editor.line == (app.path.as_uri(), 4)

    asyncio.run(flow())


def test_resumed_while_the_file_opens(app):
    async def flow():
        _debugging(app)
        app.editor.while_opening = lambda: setattr(app.controls.debugger, "stopped", None)
        await _stop_at(app)
        assert app.editor.line is None and app.editor.said == []

    asyncio.run(flow())


def test_stop_in_an_unknown_or_unreadable_file(app):
    async def flow():
        _debugging(app)
        stop = Stop("pause", "", 1, None, 0)
        app.controls.debugger.stopped = stop
        app.controls.on_stopped(stop)
        await asyncio.sleep(0.01)
        assert app.controls.status().startswith("Paused") and app.editor.opened == []
        app.editor.missing = True
        await _stop_at(app)
        assert app.editor.line is None and _enabled(app.controls) == "continue over into out"

    asyncio.run(flow())


def test_pause_waits_for_the_next_event(app):
    async def flow():
        _debugging(app)
        c = app.controls
        c.refresh()
        await c.pause_button.on_click(None)
        assert c.status() == "Pausing: the app stops at its next event" and _enabled(c) == ""
        await _stop_at(app)
        await _resume(app)
        assert c.status() == "Debugging"
        c.debugger.error = "not debugging"  # still starting
        await c.pause_button.on_click(None)
        assert c.status() == "Debugging"

    asyncio.run(flow())


def test_commands(app):
    async def flow():
        _debugging(app)
        c = app.controls
        for button in (c.continue_button, *c.step_buttons):
            await button.on_click(None)
        assert c.debugger.calls == ["resume", "step_over", "step_into", "step_out"]
        c.debugger.error = "the app is not paused"
        await c.continue_button.on_click(None)  # a second click on its way: no error

    asyncio.run(flow())


def test_breakpoints_reach_the_running_app(app):
    async def flow():
        c, points, path = app.controls, app.editor.breakpoints, app.path
        points.set(path, [2])
        c.sync_breakpoints()  # not debugging
        assert c.debugger.calls == []
        await c.start()
        assert c.debugger.calls == [("start", {path: [2]})]
        _debugging(app)
        c.sync_breakpoints()
        assert len(c.debugger.calls) == 1  # nothing changed
        points.set(path, [2, 5])
        c.sync_breakpoints()
        assert c.debugger.calls[1:] == [("a.py", [2, 5])]
        c.on_breakpoints(path, [2])  # late: the answer to the first one
        c.on_breakpoints(path, [2, 7])  # line 5 is a comment
        await asyncio.sleep(0.01)
        assert points.get(path) == [2, 7]
        assert len(c.debugger.calls) == 2  # and it isn't sent again
        points.set(path, [])
        c.sync_breakpoints()
        assert c.debugger.calls[2:] == [("a.py", [])]

    asyncio.run(flow())


def test_code_edited_while_debugging(app):
    async def flow():
        c, points, path = app.controls, app.editor.breakpoints, app.path
        c.edited(path)  # before the run: it is saved by then
        points.set(path, [5])
        await c.start()
        _debugging(app)
        assert c.status() == "Debugging"
        c.edited(path)
        assert c.status() == "Debugging · Code changed: restart to apply"
        points.set(path, [6])  # a line was inserted above; the app still runs the old text
        c.sync_breakpoints()
        c.on_breakpoints(path, [9])
        await asyncio.sleep(0.01)
        assert points.get(path) == [6] and len(c.debugger.calls) == 1
        points.set(path, [])  # the user doesn't want it anymore
        c.sync_breakpoints()
        assert c.debugger.calls[1:] == [("a.py", [])]
        # Edited again while uv was working: the run starts with the saved text.
        app.editor.tabs.tabs = [SimpleNamespace(path=path, dirty=True)]
        await c.start()
        assert c.status().endswith("Code changed: restart to apply")
        app.editor.tabs.tabs = []
        await c.start()
        assert c.status() == "Debugging"

    asyncio.run(flow())


def test_nothing_happens_while_the_studio_closes(app):
    async def flow():
        app.controls.studio.closing = True
        app.page.run_task = None  # the page is gone
        app.controls.on_stopped(Stop("breakpoint", "", 1, app.path, 3))
        app.controls.on_resumed()
        app.controls.on_breakpoints(app.path, [1])

    asyncio.run(flow())


def test_debug_tab_follows_the_pauses(app):
    async def flow():
        _debugging(app)
        await _stop_at(app, 3)
        assert (app.controls.panel.calls, app.tabs) == ([1], [2])
        app.controls.debugger.stopped = None
        app.controls.on_resumed()
        await _stop_at(app, 4)  # a step: the user may have gone to the Console
        assert (app.controls.panel.calls, app.tabs) == ([1, 1], [2])
        await _resume(app)
        assert app.controls.panel.calls[-1] == "clear"
        await _stop_at(app, 3)
        assert app.tabs == [2, 2]

    asyncio.run(flow())


def test_frame_click_goes_to_its_line(app):
    async def flow():
        _debugging(app)
        await _stop_at(app, 3)
        await app.controls.show_line(app.path, 9)
        uri = app.path.as_uri()
        assert app.editor.revealed[-1] == (uri, 9) and app.editor.line == (uri, 3)

    asyncio.run(flow())


def test_an_error_shows_under_its_line(app):
    async def fail(error, text):
        stop = Stop("exception", text, 1, app.path, 3, error)
        app.controls.debugger.stopped = stop
        app.controls.on_stopped(stop)
        await asyncio.sleep(0.01)

    async def flow():
        _debugging(app)
        await fail("KeyError", "'missing'")
        assert app.editor.message == "KeyError: 'missing'"
        assert app.controls.status().startswith("Stopped by KeyError at a.py:3 — ")
        assert app.editor.said == ["Stopped by KeyError at a.py:3. KeyError: 'missing'"]
        await fail("ValueError", "")
        assert app.editor.message == "ValueError"
        await _stop_at(app, 4)
        assert app.editor.message is None

    asyncio.run(flow())


def test_stop_on_errors_is_remembered(app):
    def reopened():
        return DebugControls(app.controls.studio, app.page, app.editor, app.runner, lambda: None)

    async def flow():
        c = app.controls
        await c.start()
        assert c.debugger.exceptions == ["userUnhandled"]
        c.panel.errors.value = False
        c.errors_changed(None)
        assert c.debugger.exceptions == []  # at once
        await c.start()
        assert c.debugger.exceptions == []
        assert reopened().panel.errors.value is False
        c.panel.errors.value = True
        c.errors_changed(None)
        assert reopened().panel.errors.value is True

    asyncio.run(flow())
