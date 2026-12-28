"""The debugger client (RF-018): with the real debugpy, and with a fake one for the failures."""

import json
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from pydei.studio import debugger as module
from pydei.studio.debugger import Debugger, DebuggerError
from pydei.studio.runner import AppRunner
from pydei.studio.strings import TEXT

PYTHON = Path(sys.executable)


def wait_until(predicate, timeout: float = 20) -> None:
    end = time.monotonic() + timeout
    while not predicate():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.02)


class Recorder:
    """A debugger and everything it and its runner reported, in order."""

    def __init__(self, runner) -> None:
        self.stops: list = []
        self.resumed = 0
        self.lines: list = []
        self.debugger = Debugger(
            runner,
            on_stopped=self.stops.append,
            on_resumed=self._on_resumed,
            on_breakpoints=lambda path, lines: self.lines.append((path, lines)),
        )

    def _on_resumed(self) -> None:
        self.resumed += 1

    def wait_stop(self, count: int = 1):
        wait_until(lambda: len(self.stops) >= count)
        return self.stops[count - 1]


# With the real debugpy

CODE = """\
import threading
import time

def handler(name):
    note = name + "!"
    # a comment
    print(note)
    return note

handler("olá")
print("end")
"""

LOOP = """\
import threading
import time

def work():
    n = 0
    while True:
        n += 1
        time.sleep(0.01)

threading.Thread(target=work, daemon=True).start()
print("ready")
threading.Event().wait()
"""


class Real(Recorder):
    def __init__(self, folder: Path, code: str) -> None:
        self.main = folder / "Café App" / "src" / "main.py"
        self.main.parent.mkdir(parents=True)
        self.main.write_text(code, encoding="utf-8")
        self.out: list = []
        self.exits: list = []
        self.runner = AppRunner(
            self.main.parent.parent, PYTHON, lambda s, x: self.out.append((s, x)), self.exits.append
        )
        super().__init__(self.runner)


@pytest.fixture
def real(tmp_path):
    made = []

    def make(code: str = CODE) -> Real:
        made.append(Real(tmp_path, code))
        return made[-1]

    yield make
    for app in made:
        app.runner.stop()


def test_breakpoint_variable_and_end(real):
    app = real()
    app.debugger.start({app.main: [7]})
    stop = app.wait_stop()
    assert (stop.reason, stop.path, stop.line) == ("breakpoint", app.main, 7)
    assert app.debugger.stopped == stop
    trace = app.debugger.request("stackTrace", threadId=stop.thread_id).result(10)
    frame = trace["stackFrames"][0]
    value = app.debugger.request("evaluate", expression="note", frameId=frame["id"]).result(10)
    assert (frame["name"], value["result"]) == ("handler", "'olá!'")
    app.debugger.resume()
    wait_until(lambda: app.exits)
    assert app.exits == [0]
    assert app.out == [("stdout", "olá!"), ("stdout", "end")]
    assert app.debugger.stopped is None
    assert app.resumed == 1


ERRORS = """\
import asyncio
from pydei.runtime.events import Event, dispatch

def helper(data):
    return data["missing"]

def handled(event):
    try:
        helper({})
    except KeyError:
        print("handled")

def plain(event):
    helper({})

async def later(event):
    await asyncio.sleep(0)
    raise ValueError("two\\nlines")

def empty(event):
    raise ValueError

async def main():
    for method in (handled, plain, later, empty):
        await dispatch(method, Event("on_click", None, None), lambda name, exc: print(name))

asyncio.run(main())
"""


def test_stops_where_an_event_fails(real):
    app = real(ERRORS)
    app.debugger.start({}, ["userUnhandled"])
    for count, expected in enumerate(
        [("KeyError", "'missing'", 5), ("ValueError", "two\nlines", 18), ("ValueError", "", 21)], 1
    ):
        stop = app.wait_stop(count)
        assert (stop.reason, stop.error, stop.text, stop.line) == ("exception", *expected)
        app.debugger.resume()
    wait_until(lambda: app.exits)
    # as without the debugger: the app reports each error and goes on
    assert [line for _, line in app.out] == ["handled", "plain", "later", "empty"]


def test_errors_can_be_turned_off_while_paused(real):
    app = real(ERRORS)
    app.debugger.start({}, ["userUnhandled"])
    app.wait_stop()
    app.debugger.set_exceptions([])
    app.debugger.resume()
    wait_until(lambda: app.exits)
    assert len(app.stops) == 1


def test_variables_without_python_internals(real):
    code = (
        "class Note:\n    def __init__(self):\n        self.text = 'a'\n\n    def go(self): ...\n\n"
    )
    app = real(code + "def f(note):\n    print(note)\n\nf(Note())\n")
    app.debugger.start({app.main: [8]})
    stop = app.wait_stop()

    def ask(command, **arguments):
        return app.debugger.request(command, **arguments).result(10)

    frame = ask("stackTrace", threadId=stop.thread_id)["stackFrames"][0]
    scope = ask("scopes", frameId=frame["id"])["scopes"][0]
    (note,) = ask("variables", variablesReference=scope["variablesReference"])["variables"]
    children = ask("variables", variablesReference=note["variablesReference"])["variables"]
    assert (note["name"], [c["name"] for c in children]) == ("note", ["text"])


def test_steps(real):
    app = real(CODE)
    app.debugger.start({app.main: [10]})
    app.wait_stop()
    app.debugger.step_into()
    assert (app.wait_stop(2).reason, app.stops[1].line) == ("step", 5)
    app.debugger.step_over()
    assert app.wait_stop(3).line == 7
    app.debugger.step_out()
    assert app.wait_stop(4).line in (10, 11)
    assert app.resumed == 3  # each step leaves the paused state


def test_breakpoint_on_a_comment_moves(real):
    app = real()
    app.debugger.start({app.main: [7, 6]})
    app.wait_stop()
    assert app.lines == [(app.main, [7, 5])]


def test_pause_and_breakpoints_while_running(real):
    app = real(LOOP)
    app.debugger.start({})
    wait_until(lambda: ("stdout", "ready") in app.out)
    app.debugger.set_breakpoints(app.main, [7])
    assert app.wait_stop().line == 7
    app.debugger.set_breakpoints(app.main, [])
    app.debugger.resume()
    wait_until(lambda: app.resumed == 1)
    time.sleep(0.3)
    assert len(app.stops) == 1  # the breakpoint is gone
    app.debugger.pause()  # the main thread is blocked: the worker has to stop
    stop = app.wait_stop(2)
    assert (stop.reason, stop.path) == ("pause", app.main)


def test_stop_while_paused_leaves_no_process(real):
    app = real()
    app.debugger.start({app.main: [7]})
    app.wait_stop()
    port = app.runner.debug_port
    app.runner.stop()
    assert app.exits == [None]
    wait_until(lambda: app.debugger.stopped is None)
    assert app.resumed == 1
    netstat = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    listening = [x for x in netstat.splitlines() if f"127.0.0.1:{port} " in x and "LISTEN" in x]
    assert listening == []


def test_restart_while_paused(real):
    app = real()
    app.debugger.start({app.main: [7]})
    app.wait_stop()
    app.debugger.start({app.main: [5]})
    assert app.resumed == 1
    assert app.wait_stop(2).line == 5
    time.sleep(0.3)
    assert (app.resumed, len(app.stops)) == (1, 2)


@pytest.mark.parametrize("restart", [False, True])
def test_debugpy_ends_with_the_app(real, restart):
    """Its adapter is a process that outlives the app until the client disconnects."""
    app = real("import time\ntime.sleep(1)\n")
    app.debugger.start({})
    session = app.debugger._session
    wait_until(lambda: session.ready)
    if restart:
        app.debugger._session = None  # what start() does before it ends the old run
    wait_until(lambda: session.connection._closed)


def test_child_python_process_does_not_hang(real):
    app = real(
        "import subprocess, sys\n"
        "print(subprocess.run([sys.executable, '-c', 'print(42)'], capture_output=True).stdout)\n"
    )
    app.debugger.start({})
    wait_until(lambda: app.exits)
    assert app.exits == [0]


def test_syntax_error_ends_with_the_traceback(real):
    app = real("def broken(:\n")
    app.debugger.start({})
    wait_until(lambda: app.exits)
    assert app.exits[0] != 0
    assert any("SyntaxError" in line for _, line in app.out)


def test_exception_in_an_async_handler(real):
    # The runtime catches handler errors: "userUnhandled" stops where they leave the user's code.
    app = real(
        "from pydei.runtime.events import dispatch\n"
        "import asyncio\n"
        "async def handler(e):\n"
        "    raise ValueError('boom')\n"
        "asyncio.run(dispatch(handler, None, lambda *a: None))\n"
    )
    app.debugger.start({}, exceptions=["userUnhandled"])
    stop = app.wait_stop()
    assert (stop.reason, stop.line) == ("exception", 4)
    assert "ValueError" in stop.text or "boom" in stop.text


# With a fake debugpy


class FakeRunner:
    """Stands for AppRunner; `answer(message)` gives the messages to send back."""

    def __init__(self, answer=None) -> None:
        self.answer = answer
        self.output: list = []
        self.running = False
        self.stopped = 0
        self.received: list = []
        self.client: socket.socket | None = None
        self.server = socket.create_server(("127.0.0.1", 0))
        self.debug_port = self.server.getsockname()[1]
        if answer is None:
            self.server.close()

    def on_output(self, stream: str, line: str) -> None:
        self.output.append((stream, line))

    def start(self, debug: bool = False) -> None:
        self.running = True
        if self.answer is not None:
            threading.Thread(target=self._serve, daemon=True).start()

    def is_running(self) -> bool:
        return self.running

    def stop(self) -> None:
        self.running = False
        self.stopped += 1

    def _serve(self) -> None:
        try:
            self._talk()
        except OSError:  # the connection was dropped
            pass

    def _talk(self) -> None:
        self.client, _ = self.server.accept()
        file = self.client.makefile("rb")
        while line := file.readline():
            size = int(line.split(b":")[1])
            while file.readline().strip():
                pass
            message = json.loads(file.read(size))
            self.received.append(message)
            for reply in self.answer(message):
                self.send(reply)

    def send(self, message: dict) -> None:
        body = json.dumps(message).encode()
        self.client.sendall(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))


def ok(message: dict, **body) -> dict:
    return {"type": "response", "request_seq": message["seq"], "success": True, "body": body}


def polite(message: dict) -> list[dict]:
    if message["command"] == "hang":
        return []
    if message["command"] == "refuse":
        return [{**ok(message), "success": False, "message": "no way"}]
    if message["command"] == "attach":
        return [{"type": "event", "event": "initialized"}, ok(message)]
    return [ok(message)]


def connected(answer=polite) -> tuple[FakeRunner, Recorder]:
    runner = FakeRunner(answer)
    recorder = Recorder(runner)
    recorder.debugger.start({})
    wait_until(lambda: any(m["command"] == "configurationDone" for m in runner.received))
    return runner, recorder


def test_refused_request_fails():
    _, recorder = connected()
    with pytest.raises(DebuggerError, match="no way"):
        recorder.debugger.request("refuse").result(5)


def test_unanswered_request_times_out(monkeypatch):
    monkeypatch.setattr(module, "REQUEST_TIMEOUT", 0.1)
    _, recorder = connected()
    with pytest.raises(DebuggerError):
        recorder.debugger.request("hang").result(5)


def test_lost_connection_fails_pending_requests():
    runner, recorder = connected()
    future = recorder.debugger.request("hang")
    wait_until(lambda: runner.received[-1]["command"] == "hang")
    runner.client.shutdown(socket.SHUT_RDWR)
    with pytest.raises(DebuggerError):
        future.result(5)
    with pytest.raises(DebuggerError):
        recorder.debugger.request("threads").result(5)


def test_no_connection_ends_the_app(monkeypatch):
    monkeypatch.setattr(module, "START_TIMEOUT", 0.2)
    runner = FakeRunner()
    Recorder(runner).debugger.start({})
    wait_until(lambda: runner.stopped)
    [(stream, line)] = runner.output
    assert stream == "stderr" and line.startswith(TEXT["debug_failed"].partition("{")[0])


def test_refused_start_ends_the_app():
    def refuse(message: dict) -> list[dict]:
        return [{**ok(message), "success": False, "message": "bad version"}]

    runner = FakeRunner(refuse)
    Recorder(runner).debugger.start({})
    wait_until(lambda: runner.stopped)
    assert "bad version" in runner.output[0][1]


def test_connection_lost_while_starting_ends_the_app():
    runner = FakeRunner(lambda message: runner.client.shutdown(socket.SHUT_RDWR) or [])
    Recorder(runner).debugger.start({})
    wait_until(lambda: runner.stopped)
    assert len(runner.output) == 1


def test_stop_while_starting_is_not_an_error():
    def killed(message: dict) -> list[dict]:
        # as with taskkill: the connection drops a little before the process is seen as ended
        runner.client.shutdown(socket.SHUT_RDWR)
        time.sleep(0.1)
        runner.running = False
        return []

    runner = FakeRunner(killed)
    Recorder(runner).debugger.start({})
    wait_until(lambda: runner.received and not runner.running)
    time.sleep(1)
    assert (runner.output, runner.stopped) == ([], 0)


def test_app_that_ends_before_connecting_is_not_an_error(monkeypatch):
    monkeypatch.setattr(module, "START_TIMEOUT", 0.3)
    runner = FakeRunner()
    Recorder(runner).debugger.start({})
    runner.running = False
    time.sleep(0.6)
    assert (runner.output, runner.stopped) == ([], 0)


def test_commands_without_a_paused_app_fail():
    debugger = Recorder(FakeRunner()).debugger
    for command in (debugger.resume, debugger.step_over, debugger.pause):
        with pytest.raises(DebuggerError):
            command().result(1)
    debugger.set_breakpoints(Path("main.py"), [1])  # not running: nothing to tell
