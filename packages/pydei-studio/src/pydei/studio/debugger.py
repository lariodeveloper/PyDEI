"""Runs the app under debugpy and talks to it by DAP (see the debug-client spec). No Flet here."""

import itertools
import socket
import threading
import time
from collections.abc import Callable, Sequence
from concurrent.futures import Future
from dataclasses import dataclass, replace
from pathlib import Path

from pylsp_jsonrpc.streams import JsonRpcStreamReader, JsonRpcStreamWriter

from .environment import find_runtime_dir
from .runner import AppRunner
from .strings import TEXT

START_TIMEOUT = 30.0  # seconds: the first run after installing debugpy took up to 9
REQUEST_TIMEOUT = 10.0
EXIT_GRACE = 0.5  # a killed app drops the connection a little before its process ends
CONNECT_TIMEOUT = 0.1  # short: a refused connection takes this long on Windows

# Python's own names in an object only get in the way of the user's.
_PRESENTATION = {"special": "hide", "function": "hide", "class": "hide", "protected": "inline"}

_NO_DESCRIPTION = "exception: no description"  # what debugpy says of an empty message


class DebuggerError(Exception):
    """A request was refused or not answered, or there is no debugger to ask."""


@dataclass(frozen=True)
class Stop:
    """Where the app is paused; `path` is None when the place is unknown."""

    reason: str  # "breakpoint", "step", "pause", "exception"
    text: str  # the error's message, in an exception
    thread_id: int
    path: Path | None
    line: int
    error: str = ""  # its type


def _library_rules() -> list[dict]:
    """PyDEI is library code even in the workspace, where it isn't in site-packages.

    Without this the debugger misses the errors of `async def` handlers.
    """
    runtime = find_runtime_dir()
    if runtime is None:
        return []
    folders = (runtime, runtime.parent / "pydei-core")
    return [{"path": str(folder / "src" / "**"), "include": False} for folder in folders]


def _with_error(stop: Stop, info: Future) -> Stop:
    """The stop with the error that `exceptionInfo` tells about."""
    body = {} if info.exception() else info.result()
    # debugpy writes a note after the type: "KeyError       (note: full exception trace is ..."
    name = (body.get("exceptionId") or stop.text).split("  ")[0]
    text = body.get("description") or ""
    return replace(stop, error=name, text="" if text == _NO_DESCRIPTION else text)


class _Connection:
    """Requests, answers and events over one socket. Callbacks run on its reader thread."""

    def __init__(
        self,
        sock: socket.socket,
        on_event: Callable[[str, dict], None],
        on_close: Callable[[], None],
    ) -> None:
        self._sock = sock
        self._on_event = on_event
        self._on_close = on_close
        self._writer = JsonRpcStreamWriter(sock.makefile("wb"))
        self._numbers = itertools.count(1)
        self._lock = threading.Lock()
        self._pending: dict[int, tuple[Future, threading.Timer]] = {}
        self._closed = False
        threading.Thread(target=self._read, daemon=True).start()

    def request(self, command: str, arguments: dict, timeout: float) -> Future:
        future: Future = Future()
        with self._lock:
            if self._closed:
                future.set_exception(DebuggerError("not connected"))
                return future
            seq = next(self._numbers)
            timer = threading.Timer(timeout, self._fail, args=(seq, f"{command}: no answer"))
            timer.daemon = True
            self._pending[seq] = (future, timer)
        timer.start()
        self._writer.write(
            {"seq": seq, "type": "request", "command": command, "arguments": arguments}
        )
        return future

    def _take(self, seq: int) -> Future | None:
        with self._lock:
            future, timer = self._pending.pop(seq, (None, None))
        if timer is not None:
            timer.cancel()
        return future

    def _fail(self, seq: int, message: str) -> None:
        if (future := self._take(seq)) is not None:
            future.set_exception(DebuggerError(message))

    def _read(self) -> None:
        try:
            JsonRpcStreamReader(self._sock.makefile("rb")).listen(self._consume)
        except OSError:  # the app was killed
            pass
        with self._lock:
            self._closed = True
            pending = list(self._pending)
        for seq in pending:
            self._fail(seq, "the app has ended")
        self._sock.close()
        self._on_close()

    def _consume(self, message: dict) -> None:
        if message["type"] == "event":
            self._on_event(message["event"], message.get("body") or {})
        elif message["type"] == "response":
            if not message["success"]:
                self._fail(message["request_seq"], message.get("message") or "refused")
            elif (future := self._take(message["request_seq"])) is not None:
                future.set_result(message.get("body") or {})


class _Session:
    """One debug run: it is over when `Debugger._session` is no longer this one."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.initialized = threading.Event()
        self.connection: _Connection | None = None
        self.ready = False  # debugpy takes breakpoints


class Debugger:
    """Debugs the app of an AppRunner, which keeps owning its process, output and exit.

    Callbacks run on the client's threads: on_stopped(stop); on_resumed() when a paused app runs
    again or ends; on_breakpoints(path, lines) with the real line of each breakpoint of the file.
    """

    def __init__(
        self,
        runner: AppRunner,
        on_stopped: Callable[[Stop], None] = lambda stop: None,
        on_resumed: Callable[[], None] = lambda: None,
        on_breakpoints: Callable[[Path, list[int]], None] = lambda path, lines: None,
    ) -> None:
        self.runner = runner
        self.on_stopped = on_stopped
        self.on_resumed = on_resumed
        self.on_breakpoints = on_breakpoints
        self.stopped: Stop | None = None
        self._lock = threading.RLock()
        self._breakpoints: dict[Path, list[int]] = {}
        self._exceptions: list[str] = []
        self._session: _Session | None = None
        runner.is_paused = lambda: self.stopped is not None

    def start(self, breakpoints: dict[Path, list[int]], exceptions: Sequence[str] = ()) -> None:
        """(Re)start the app under the debugger; takes as long as AppRunner.start().

        breakpoints: lines from 1 for each file; exceptions: debugpy's filters ("userUnhandled").
        """
        self._session = None  # nothing more from the old run
        self._resumed()
        self._breakpoints = {path: list(lines) for path, lines in breakpoints.items()}
        self._exceptions = list(exceptions)
        self.runner.start(debug=True)
        session = self._session = _Session(self.runner.debug_port)
        threading.Thread(target=self._connect, args=(session,), daemon=True).start()

    def _alive(self, session: _Session) -> bool:
        return (
            session is self._session
            and self.runner.debug_port == session.port
            and self.runner.is_running()
        )

    def _connect(self, session: _Session) -> None:
        try:
            sock = self._open_socket(session)
            if sock is None:
                return
            session.connection = _Connection(
                sock,
                on_event=lambda name, body: self._on_event(session, name, body),
                on_close=lambda: self._on_close(session),
            )
            self._handshake(session)
        except (DebuggerError, TimeoutError) as exc:
            time.sleep(EXIT_GRACE)
            if self._alive(session):  # it would wait for a debugger forever
                self.runner.on_output("stderr", TEXT["debug_failed"].format(error=exc))
                self.runner.stop()

    def _open_socket(self, session: _Session) -> socket.socket | None:
        """Connect as soon as debugpy listens; None when the app ends first."""
        end = time.monotonic() + START_TIMEOUT
        while self._alive(session):
            try:
                sock = socket.create_connection(("127.0.0.1", session.port), CONNECT_TIMEOUT)
            except OSError:
                if time.monotonic() > end:
                    text = TEXT["debug_no_connection"].format(seconds=round(START_TIMEOUT))
                    raise DebuggerError(text) from None
                time.sleep(0.03)
            else:
                sock.settimeout(None)
                return sock
        return None

    def _handshake(self, session: _Session) -> None:
        def ask(command: str, **arguments: object) -> Future:
            return session.connection.request(command, arguments, START_TIMEOUT)

        ask("initialize", adapterID="debugpy", clientID="pydei", pathFormat="path").result()
        # answered only after configurationDone
        attached = ask(
            "attach",
            justMyCode=True,
            subProcess=False,
            rules=_library_rules(),
            variablePresentation=_PRESENTATION,
        )
        attached.add_done_callback(lambda future: session.initialized.set())  # a refusal
        if not session.initialized.wait(START_TIMEOUT):
            raise DebuggerError("attach: no answer")
        if attached.done():
            attached.result()  # raises when refused
        with self._lock:
            session.ready = True
            for path in self._breakpoints:
                self._send_breakpoints(session, path)
            filters = ask("setExceptionBreakpoints", filters=self._exceptions)
        filters.result()
        ask("configurationDone").result()
        attached.result()

    def _on_event(self, session: _Session, name: str, body: dict) -> None:
        if name == "initialized":
            session.initialized.set()
        elif name == "terminated":  # debugpy's adapter stays alive until the client leaves
            session.connection.request("disconnect", {}, REQUEST_TIMEOUT)
        elif session is not self._session:
            return
        elif name == "stopped":
            arguments = {"threadId": body["threadId"], "levels": 1}
            trace = session.connection.request("stackTrace", arguments, REQUEST_TIMEOUT)
            trace.add_done_callback(lambda future: self._on_place(session, body, future))
        elif name == "continued":
            self._resumed()

    def _on_place(self, session: _Session, body: dict, trace: Future) -> None:
        if session is not self._session:
            return
        frames = [] if trace.exception() else trace.result()["stackFrames"]
        frame = frames[0] if frames else {}
        path = frame.get("source", {}).get("path")
        stop = Stop(
            reason=body["reason"],
            text=body.get("text") or "",
            thread_id=body["threadId"],
            path=Path(path) if path else None,
            line=frame.get("line", 0),
        )
        if stop.reason != "exception":
            self._stopped_at(session, stop)
            return
        info = session.connection.request(
            "exceptionInfo", {"threadId": stop.thread_id}, REQUEST_TIMEOUT
        )
        info.add_done_callback(lambda future: self._stopped_at(session, _with_error(stop, future)))

    def _stopped_at(self, session: _Session, stop: Stop) -> None:
        if session is self._session:
            self.stopped = stop
            self.on_stopped(stop)

    def _on_close(self, session: _Session) -> None:
        if session is self._session:
            self._resumed()

    def _resumed(self) -> None:
        with self._lock:
            was_stopped, self.stopped = self.stopped, None
        if was_stopped is not None:
            self.on_resumed()

    # Commands: none of them waits for the app

    def request(self, command: str, **arguments: object) -> Future:
        """Send any DAP request; the future has the answer's body or a DebuggerError."""
        session = self._session
        if session is None or not session.ready:
            future: Future = Future()
            future.set_exception(DebuggerError("not debugging"))
            return future
        return session.connection.request(command, arguments, REQUEST_TIMEOUT)

    def set_breakpoints(self, path: Path, lines: list[int]) -> None:
        """Replace the breakpoints of a file; on_breakpoints tells where they landed."""
        with self._lock:
            self._breakpoints[path] = list(lines)
            session = self._session
            if session is not None and session.ready:  # else they go with the start
                self._send_breakpoints(session, path)

    def set_exceptions(self, filters: Sequence[str]) -> None:
        """Replace the exception filters given to start()."""
        with self._lock:
            self._exceptions = list(filters)
            session = self._session
            if session is not None and session.ready:
                arguments = {"filters": self._exceptions}
                session.connection.request("setExceptionBreakpoints", arguments, REQUEST_TIMEOUT)

    def _send_breakpoints(self, session: _Session, path: Path) -> None:
        arguments = {
            "source": {"path": str(path)},
            "breakpoints": [{"line": line} for line in self._breakpoints[path]],
        }

        def landed(future: Future) -> None:
            if session is self._session and future.exception() is None:
                self.on_breakpoints(path, [b["line"] for b in future.result()["breakpoints"]])

        answer = session.connection.request("setBreakpoints", arguments, REQUEST_TIMEOUT)
        answer.add_done_callback(landed)

    def _on_thread(self, command: str) -> Future:
        stop = self.stopped
        if stop is None:
            future: Future = Future()
            future.set_exception(DebuggerError("the app is not paused"))
            return future
        return self.request(command, threadId=stop.thread_id)

    def resume(self) -> Future:
        return self._on_thread("continue")

    def step_over(self) -> Future:
        return self._on_thread("next")

    def step_into(self) -> Future:
        return self._on_thread("stepIn")

    def step_out(self) -> Future:
        return self._on_thread("stepOut")

    def pause(self) -> Future:
        """Pause at the next line of the user's code, in whatever thread runs it."""
        return self.request("pause", threadId="*")
