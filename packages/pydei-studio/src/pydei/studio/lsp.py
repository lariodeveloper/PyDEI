"""Talks to pylsp for the open project (spec 2026-12-13-language-server-client). No Flet here."""

import os
import queue
import re
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future
from pathlib import Path
from typing import Any

from pylsp_jsonrpc.endpoint import Endpoint
from pylsp_jsonrpc.streams import JsonRpcStreamReader, JsonRpcStreamWriter

from .runner import kill_tree
from .strings import TEXT

SHUTDOWN_TIMEOUT = 2.0  # seconds for the answer to shutdown, then again for the process to end
RESTART_DELAY = 1.0
CRASH_WINDOW = 60.0
MAX_CRASHES = 3  # crashes within CRASH_WINDOW before giving up until the next start()
STDERR_LINES = 50
WARMUP_NAME = "__pydei_warmup__.py"  # a document only the server sees: never on disk
WARMUP_TEXT = "import os\nos."

_EOL = re.compile(r"\r\n|\r|\n")


def _offset(text: str, starts: list[int], position: dict) -> int:
    """The str index of an LSP position (line, UTF-16 character), clamped to its line."""
    line = position["line"]
    if line >= len(starts):
        return len(text)
    index = starts[line]
    end = starts[line + 1] if line + 1 < len(starts) else len(text)
    units = position["character"]
    while units > 0 and index < end and text[index] not in "\r\n":
        units -= 2 if ord(text[index]) > 0xFFFF else 1
        index += 1
    return index


def apply_changes(text: str, changes: list[dict]) -> str:
    """Apply LSP content changes in order; a change without `range` replaces the whole text."""
    for change in changes:
        if "range" not in change:
            text = change["text"]
            continue
        starts = [0, *(m.end() for m in _EOL.finditer(text))]
        start = _offset(text, starts, change["range"]["start"])
        end = _offset(text, starts, change["range"]["end"])
        text = text[:start] + change["text"] + text[end:]
    return text


class ServerStopped(Exception):
    """The language server ended before answering."""


class _Dispatcher:
    """Answers the server's requests (with null) and hands its notifications on."""

    def __init__(self, on_notification: Callable[[str, dict], None]) -> None:
        self.on_notification = on_notification

    def __getitem__(self, method: str) -> Callable[[dict], Any]:
        if method == "workspace/configuration":
            return lambda params: [None for _ in params.get("items", [])]
        return lambda params: self.on_notification(method, params)


class _Run:
    """One pylsp process and its conversation."""

    def __init__(self, process: subprocess.Popen, dispatcher: "_Dispatcher") -> None:
        self.process = process
        # Messages go through a queue to one writer thread: a server that stops reading fills the
        # pipe, and then only that thread waits (never the Flet loop, and never under the lock).
        self.outbox: queue.Queue[dict | None] = queue.Queue()
        self.endpoint = Endpoint(dispatcher, self.outbox.put)
        self.ready = False
        self.stopping = False
        self.queued: list[tuple[str, dict, Future]] = []  # requests sent once ready
        self.pending: set[Future] = set()  # requests without an answer
        self.stderr: deque[str] = deque(maxlen=STDERR_LINES)
        self.stderr_reader: threading.Thread | None = None


class LanguageServer:
    """pylsp for one project, fed with the documents open in the editor.

    Callbacks run on the client's threads: on_notification(method, params) for what the server
    sends, on_status(message) when it stops by itself, on_reset() whenever a server goes away.
    """

    def __init__(
        self,
        root: Path,
        python: Path,
        on_notification: Callable[[str, dict], None] = lambda method, params: None,
        on_status: Callable[[str], None] = lambda message: None,
        command: list[str] | None = None,
        on_reset: Callable[[], None] = lambda: None,
    ) -> None:
        self.root = root
        self.python = python
        self.on_notification = on_notification
        self.on_status = on_status
        self.on_reset = on_reset  # what the server said (diagnostics) no longer holds
        self.command = command or [sys.executable, "-m", "pylsp"]
        self._lock = threading.RLock()
        self._docs: dict[str, list] = {}  # uri -> [text, version]
        self._run: _Run | None = None
        self._wanted = False  # between start() and stop()
        self._stops = 0  # how many times it was told to stop
        self._crashes: deque[float] = deque()
        self._timer: threading.Timer | None = None
        self._environment: object = None  # what ensure() last started with

    # Process

    def start(self) -> None:
        """Start pylsp (restart it when running); returns without waiting for it."""
        stops = self._stop()
        with self._lock:
            if self._stops != stops:  # told to stop, or started again, while the old one ended
                return
            self._wanted = True
            self._crashes.clear()
        self._relaunch()

    def ensure(self, environment: object) -> None:
        """Start pylsp unless it runs for this same environment (any comparable stamp)."""
        if self.is_running() and environment == self._environment:
            return
        self._environment = environment
        self.start()

    def _relaunch(self) -> None:
        with self._lock:
            if not self._wanted or self._run is not None:
                return
            try:
                self._launch()
                return
            except OSError as exc:
                self._wanted = False
                message = f"{TEXT['lsp_gave_up']}\n{exc}"
        self.on_status(message)

    def _launch(self) -> None:
        process = subprocess.Popen(
            self.command,
            cwd=self.root,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        def notify(method: str, params: dict) -> None:
            if run is self._run:  # not late news from a server that is gone
                self.on_notification(method, params)

        run = _Run(process, _Dispatcher(notify))
        self._run = run
        threading.Thread(target=self._write, args=(run,), daemon=True).start()
        reader = JsonRpcStreamReader(process.stdout)
        threading.Thread(target=reader.listen, args=(run.endpoint.consume,), daemon=True).start()
        run.stderr_reader = threading.Thread(target=self._read_stderr, args=(run,), daemon=True)
        run.stderr_reader.start()
        threading.Thread(target=self._wait, args=(run,), daemon=True).start()
        params = {
            "processId": os.getpid(),
            "rootUri": self.root.as_uri(),
            "rootPath": str(self.root),
            "workspaceFolders": [{"uri": self.root.as_uri(), "name": self.root.name}],
            "capabilities": {
                "textDocument": {
                    "synchronization": {"didSave": True},
                    "completion": {  # Monaco takes snippets (method parameters) and markdown
                        "completionItem": {
                            "snippetSupport": True,
                            "documentationFormat": ["markdown", "plaintext"],
                        }
                    },
                }
            },
        }
        initialized = run.endpoint.request("initialize", params)
        initialized.add_done_callback(lambda future: self._initialized(run, future))

    def _initialized(self, run: _Run, future: Future) -> None:
        if future.cancelled():
            return
        if future.exception() is not None:
            if run is self._run:  # not from this reader thread: stop() kills what it reads
                give_up = threading.Thread(
                    target=self._give_up, args=(run, future.exception()), daemon=True
                )
                give_up.start()
            return
        with self._lock:
            if run is not self._run:
                return
            run.endpoint.notify("initialized", {})
            jedi = {"environment": str(self.python)}
            # include_params has no default in pylsp: without it, methods come without parameters
            plugins = {"jedi": jedi, "jedi_completion": {"include_params": True}}
            settings = {"pylsp": {"plugins": plugins}}
            run.endpoint.notify("workspace/didChangeConfiguration", {"settings": settings})
            for uri in self._docs:
                self._did_open(run, uri)
            run.ready = True
            for method, params, result in run.queued:
                self._send(run, method, params, result)
            run.queued.clear()
            self._warm_up(run)

    def _warm_up(self, run: _Run) -> None:
        """Make Jedi load the project's Python now, not on the user's first completion."""
        uri = (self.root / WARMUP_NAME).as_uri()
        document = {"uri": uri, "languageId": "python", "version": 1, "text": WARMUP_TEXT}
        run.endpoint.notify("textDocument/didOpen", {"textDocument": document})
        position = {"line": 1, "character": 3}
        params = {"textDocument": {"uri": uri}, "position": position}

        def close(_: Future) -> None:
            with self._lock:
                if run is self._run and run.process.poll() is None:
                    run.endpoint.notify("textDocument/didClose", {"textDocument": {"uri": uri}})

        run.endpoint.request("textDocument/completion", params).add_done_callback(close)

    def _give_up(self, run: _Run, error: BaseException) -> None:
        # also fails the queued requests; not wanted any more means no restart
        if self._stop(only=run) is not None:
            self.on_status(f"{TEXT['lsp_gave_up']}\n{error}")

    @staticmethod
    def _write(run: _Run) -> None:
        writer = JsonRpcStreamWriter(run.process.stdin)
        while (message := run.outbox.get()) is not None:
            writer.write(message)  # logs and drops on a broken pipe
        try:
            run.process.stdin.close()
        except OSError:  # the server is gone
            pass

    @staticmethod
    def _read_stderr(run: _Run) -> None:
        for line in run.process.stderr:
            run.stderr.append(line.decode("utf-8", errors="replace").rstrip())

    def _wait(self, run: _Run) -> None:
        code = run.process.wait()
        with self._lock:
            crashed = self._run is run and not run.stopping
            if crashed:
                self._run = None
        if not crashed:
            return
        run.outbox.put(None)
        run.endpoint.shutdown()
        self._fail_pending(run)
        self.on_reset()
        now = time.monotonic()
        with self._lock:
            self._crashes.append(now)
            while now - self._crashes[0] > CRASH_WINDOW:
                self._crashes.popleft()
            gave_up = len(self._crashes) >= MAX_CRASHES
            if gave_up:
                self._wanted = False
            elif self._wanted:
                self._timer = threading.Timer(RESTART_DELAY, self._relaunch)
                self._timer.daemon = True
                self._timer.start()
        if gave_up:
            run.stderr_reader.join(1)
            self.on_status("\n".join([TEXT["lsp_gave_up"], *run.stderr]))
        else:
            self.on_status(TEXT["lsp_restarting"].format(code=code))

    def _fail_pending(self, run: _Run) -> None:
        with self._lock:
            pending, run.pending = run.pending, set()
        for future in pending:
            if not future.done():
                future.set_exception(ServerStopped())

    def stop(self) -> None:
        """Shut pylsp down: shutdown + exit, killed if it doesn't end in time. Never raises."""
        self._stop()

    def _stop(self, only: _Run | None = None) -> int | None:
        """The number of this stop. With `only`, None and nothing done if another run took its
        place: that one is not ours to stop."""
        with self._lock:
            if only is not None and self._run is not only:
                return None
            self._stops += 1
            stops = self._stops
            self._wanted = False
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            run, self._run = self._run, None
            if run is not None:
                run.stopping = True
        if run is None:
            return stops
        if run.ready and run.process.poll() is None:
            # in a thread with a deadline: a server that stopped reading never gets these
            polite = threading.Thread(target=self._shut_down, args=(run,), daemon=True)
            polite.start()
            polite.join(2 * SHUTDOWN_TIMEOUT)
        if run.process.poll() is None:
            kill_tree(run.process)
            try:
                run.process.wait(SHUTDOWN_TIMEOUT)
            except subprocess.TimeoutExpired:
                pass
        run.outbox.put(None)
        run.endpoint.shutdown()
        self._fail_pending(run)
        self.on_reset()
        return stops

    @staticmethod
    def _shut_down(run: _Run) -> None:
        try:
            run.endpoint.request("shutdown").result(SHUTDOWN_TIMEOUT)
            run.endpoint.notify("exit")
            run.process.wait(SHUTDOWN_TIMEOUT)
        except Exception:  # noqa: BLE001 - a stuck or dead server is killed by stop()
            pass

    @property
    def environment(self) -> object:
        """The stamp ensure() last started the server with; None before any."""
        return self._environment

    def is_running(self) -> bool:
        run = self._run
        return run is not None and run.process.poll() is None

    # Requests

    def request(self, method: str, params: dict) -> Future:
        """Ask the server; the future fails with ServerStopped if it ends first."""
        result: Future = Future()
        with self._lock:
            run = self._run
            if run is None:
                result.set_exception(ServerStopped())
                return result
            run.pending.add(result)
            if run.ready:
                self._send(run, method, params, result)
            else:
                run.queued.append((method, params, result))
        return result

    def _send(self, run: _Run, method: str, params: dict, result: Future) -> None:
        def copy(answer: Future) -> None:
            with self._lock:
                run.pending.discard(result)
            if result.done():
                return
            if answer.cancelled():
                result.set_exception(ServerStopped())
            elif answer.exception() is not None:
                result.set_exception(answer.exception())
            else:
                result.set_result(answer.result())

        run.endpoint.request(method, params).add_done_callback(copy)

    # Documents

    def _notify(self, method: str, params: dict) -> None:
        run = self._run
        if run is not None and run.ready:
            run.endpoint.notify(method, params)

    def _did_open(self, run: _Run, uri: str) -> None:
        text, version = self._docs[uri]
        document = {"uri": uri, "languageId": "python", "version": version, "text": text}
        run.endpoint.notify("textDocument/didOpen", {"textDocument": document})

    def open(self, uri: str, text: str) -> None:
        with self._lock:
            if uri in self._docs:
                self._notify("textDocument/didClose", {"textDocument": {"uri": uri}})
            self._docs[uri] = [text, 1]
            run = self._run
            if run is not None and run.ready:
                self._did_open(run, uri)

    def change(self, uri: str, changes: list[dict]) -> None:
        with self._lock:
            document = self._docs.get(uri)
            if document is None:
                return
            document[0] = apply_changes(document[0], changes)
            document[1] += 1
            identifier = {"uri": uri, "version": document[1]}
            params = {"textDocument": identifier, "contentChanges": changes}
            self._notify("textDocument/didChange", params)

    def save(self, uri: str) -> None:
        with self._lock:
            if uri in self._docs:
                self._notify("textDocument/didSave", {"textDocument": {"uri": uri}})

    def close(self, uri: str) -> None:
        with self._lock:
            if self._docs.pop(uri, None) is not None:
                self._notify("textDocument/didClose", {"textDocument": {"uri": uri}})

    def rename(self, old_uri: str, new_uri: str) -> None:
        with self._lock:
            document = self._docs.get(old_uri)
            if document is None:
                return
            self.close(old_uri)
            self.open(new_uri, document[0])

    def text(self, uri: str) -> str | None:
        """The text the server is meant to have for `uri`; None when it isn't open."""
        with self._lock:
            document = self._docs.get(uri)
            return None if document is None else document[0]
