"""Language server client (spec 2026-12-13-language-server-client)."""

import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

from pydei.studio import lsp
from pydei.studio.lsp import LanguageServer, apply_changes
from pydei.studio.problems import uri_path
from pydei.studio.strings import TEXT


def _r(l1, c1, l2, c2):
    return {"start": {"line": l1, "character": c1}, "end": {"line": l2, "character": c2}}


def test_apply_insert_delete_replace():
    assert apply_changes("ab\ncd\n", [{"range": _r(1, 1, 1, 1), "text": "X"}]) == "ab\ncXd\n"
    assert apply_changes("ab\ncd\n", [{"range": _r(0, 1, 1, 1), "text": ""}]) == "ad\n"
    assert apply_changes("ab\ncd", [{"range": _r(0, 0, 1, 2), "text": "z\nw"}]) == "z\nw"


def test_apply_in_order():
    changes = [{"range": _r(0, 0, 0, 0), "text": "a"}, {"range": _r(0, 1, 0, 1), "text": "b"}]
    assert apply_changes("", changes) == "ab"


def test_apply_line_endings():
    assert apply_changes("a\r\nb", [{"range": _r(1, 0, 1, 1), "text": "B"}]) == "a\r\nB"
    assert apply_changes("a\rb", [{"range": _r(1, 1, 1, 1), "text": "!"}]) == "a\rb!"


def test_apply_utf16_columns():
    # 😀 is 2 UTF-16 units: character 2 is right after it
    assert apply_changes("😀x", [{"range": _r(0, 2, 0, 3), "text": "y"}]) == "😀y"


def test_apply_full_text():
    assert apply_changes("old", [{"text": "new"}]) == "new"


def test_apply_end_of_document():
    assert apply_changes("ab", [{"range": _r(0, 2, 0, 2), "text": "\n"}]) == "ab\n"


# LanguageServer, against tests/fake_lsp.py

FAKE = str(Path(__file__).with_name("fake_lsp.py"))
U = "file:///C:/p/a.py"


def _wait(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def _raw(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def _uri(message: dict) -> str:
    return ((message["params"] or {}).get("textDocument") or {}).get("uri", "")


def _messages(log: Path) -> list[dict]:
    """What the server got, without the warm-up document's messages."""
    return [m for m in _raw(log) if not _uri(m).endswith(lsp.WARMUP_NAME)]


def _methods(log: Path) -> list[str]:
    return [m["method"] for m in _messages(log) if m["method"]]


def _server(tmp_path, *flags, log_name="log.jsonl", **kwargs):
    log = tmp_path / log_name
    server = LanguageServer(
        tmp_path,
        Path("C:/venv/python.exe"),
        command=[sys.executable, FAKE, str(log), *flags],
        **kwargs,
    )
    return server, log


def _ready(server):
    """Wait until the server answered initialize (a request is only sent once it did)."""
    assert server.request("test/echo", {}).result(5) == {}


def _of(log, method):
    return [m["params"] for m in _messages(log) if m["method"] == method]


def test_handshake_order(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        assert _wait(lambda: "workspace/didChangeConfiguration" in _methods(log))
        assert _methods(log)[:3] == [
            "initialize",
            "initialized",
            "workspace/didChangeConfiguration",
        ]
        init = _of(log, "initialize")[0]
        assert init["rootUri"] == tmp_path.as_uri()
        assert init["processId"] == os.getpid()
        item = init["capabilities"]["textDocument"]["completion"]["completionItem"]
        assert item["snippetSupport"] is True  # methods come with their parameters
        config = _of(log, "workspace/didChangeConfiguration")[0]
        jedi = {"environment": str(Path("C:/venv/python.exe"))}
        plugins = {"jedi": jedi, "jedi_completion": {"include_params": True}}
        assert config == {"settings": {"pylsp": {"plugins": plugins}}}
    finally:
        server.stop()


def test_document_lifecycle(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        server.open(U, "a\n")
        server.change(U, [{"range": _r(1, 0, 1, 0), "text": "b"}])
        assert server.text(U) == "a\nb"
        server.save(U)
        server.close(U)
        assert server.text(U) is None
        assert _wait(lambda: "textDocument/didClose" in _methods(log))
        opened = _of(log, "textDocument/didOpen")[0]["textDocument"]
        assert opened == {"uri": U, "languageId": "python", "version": 1, "text": "a\n"}
        changed = _of(log, "textDocument/didChange")[0]
        assert changed["textDocument"] == {"uri": U, "version": 2}
        assert changed["contentChanges"] == [{"range": _r(1, 0, 1, 0), "text": "b"}]
        assert _of(log, "textDocument/didSave") == [{"textDocument": {"uri": U}}]
        assert _of(log, "textDocument/didClose") == [{"textDocument": {"uri": U}}]
    finally:
        server.stop()


def test_rename_reopens_with_text(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        v = "file:///C:/p/b.py"
        server.open(U, "x = 1\n")
        server.rename(U, v)
        assert _wait(lambda: len(_of(log, "textDocument/didOpen")) == 2)
        assert _of(log, "textDocument/didClose") == [{"textDocument": {"uri": U}}]
        reopened = _of(log, "textDocument/didOpen")[1]["textDocument"]
        assert reopened["uri"] == v and reopened["text"] == "x = 1\n"
        assert server.text(U) is None and server.text(v) == "x = 1\n"
    finally:
        server.stop()


def test_unknown_uri_is_ignored(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        server.change(U, [{"text": "x"}])
        server.save(U)
        server.close(U)
        server.rename(U, "file:///C:/p/b.py")
        assert server.request("test/echo", {}).result(5) == {}  # everything before it arrived
        assert not [m for m in _methods(log) if m.startswith("textDocument/")]
    finally:
        server.stop()


def test_open_same_uri_replaces(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        server.open(U, "a")
        server.open(U, "x")
        assert _wait(lambda: len(_of(log, "textDocument/didOpen")) == 2)
        assert _methods(log)[-3:] == [
            "textDocument/didOpen",
            "textDocument/didClose",
            "textDocument/didOpen",
        ]
        assert _of(log, "textDocument/didOpen")[1]["textDocument"]["text"] == "x"
    finally:
        server.stop()


def test_edits_before_ready_are_in_did_open(tmp_path):
    server, log = _server(tmp_path, "--slow-init")
    server.start()
    try:
        server.open(U, "a")
        server.change(U, [{"range": _r(0, 1, 0, 1), "text": "b"}])
        assert _wait(lambda: _of(log, "textDocument/didOpen"))
        assert server.request("test/echo", {}).result(5) == {}
        opened = _of(log, "textDocument/didOpen")
        assert len(opened) == 1 and opened[0]["textDocument"]["text"] == "ab"
        assert _of(log, "textDocument/didChange") == []
    finally:
        server.stop()


def test_request_round_trip(tmp_path):
    server, _ = _server(tmp_path)
    server.start()
    try:
        assert server.request("test/echo", {"x": 1}).result(5) == {"x": 1}
    finally:
        server.stop()


def test_stop_shuts_down(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    assert server.request("test/echo", {}).result(5) == {}
    assert server.is_running()
    server.stop()
    assert _methods(log)[-2:] == ["shutdown", "exit"]
    assert not server.is_running()
    server.stop()  # stopping twice is harmless


def test_real_pylsp_completes(tmp_path):
    server = LanguageServer(tmp_path, Path(sys.executable))
    server.start()
    try:
        uri = (tmp_path / "m.py").as_uri()
        server.open(uri, "import os\nos.pa")
        params = {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 5}}
        result = server.request("textDocument/completion", params).result(60)
        items = result["items"] if isinstance(result, dict) else result
        assert any("path" in (item.get("insertText") or item["label"]) for item in items)
    finally:
        server.stop()


# Crashes and restarts


@pytest.fixture
def quick(monkeypatch):
    monkeypatch.setattr(lsp, "RESTART_DELAY", 0.05)
    monkeypatch.setattr(lsp, "SHUTDOWN_TIMEOUT", 0.3)


def test_crash_restarts_and_reopens(tmp_path, quick):
    status: list[str] = []
    server, log = _server(tmp_path, log_name="log{n}.jsonl", on_status=status.append)
    server.start()
    try:
        _ready(server)
        server.open(U, "x = 1\n")
        with pytest.raises(lsp.ServerStopped):
            server.request("test/crash", {}).result(5)
        second = tmp_path / "log2.jsonl"
        assert _wait(lambda: _of(second, "textDocument/didOpen"))
        assert status == [TEXT["lsp_restarting"].format(code=3)]
        assert _methods(second)[0] == "initialize"
        assert _of(second, "textDocument/didOpen")[0]["textDocument"]["text"] == "x = 1\n"
    finally:
        server.stop()


def test_gives_up_after_three_crashes(tmp_path, quick):
    status: list[str] = []
    server, _ = _server(tmp_path, log_name="log{n}.jsonl", on_status=status.append)
    server.open("file:///C:/p/crash.py", "")  # reopened on every restart: it always crashes
    server.start()
    assert _wait(lambda: any(m.startswith(TEXT["lsp_gave_up"]) for m in status))
    time.sleep(0.3)
    assert not server.is_running()
    assert (tmp_path / "log3.jsonl").exists() and not (tmp_path / "log4.jsonl").exists()
    assert status[:2] == [TEXT["lsp_restarting"].format(code=3)] * 2
    server.close("file:///C:/p/crash.py")
    server.start()  # an explicit start tries again
    try:
        _ready(server)
    finally:
        server.stop()


def test_pending_request_fails_on_crash(tmp_path, quick):
    server, _ = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        hanging = server.request("test/hang", {})
        server.request("test/crash", {})
        with pytest.raises(lsp.ServerStopped):
            hanging.result(5)
    finally:
        server.stop()


def test_stop_kills_server_that_ignores_shutdown(tmp_path, quick):
    status: list[str] = []
    server, _ = _server(tmp_path, "--ignore-shutdown", on_status=status.append)
    server.start()
    _ready(server)
    process = server._run.process
    began = time.monotonic()
    server.stop()
    assert time.monotonic() - began < 2
    assert process.poll() is not None
    time.sleep(0.2)
    assert status == []
    assert not server.is_running()


def test_start_twice_restarts(tmp_path, quick):
    server, _ = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        first = server._run.process
        server.start()
        _ready(server)
        assert first.poll() is not None
        assert server._run.process is not first and server.is_running()
    finally:
        server.stop()


def test_stuck_server_blocks_neither_edits_nor_stop(tmp_path, quick):
    """Final review Important 1: a server that stops reading must not freeze the Studio."""
    server, log = _server(tmp_path, "--stop-reading")
    server.start()
    assert _wait(lambda: "initialized" in _methods(log))
    time.sleep(0.2)  # ready: document notifications are being written now
    began = time.monotonic()
    server.open(U, "x = 1\n" * 5000)  # 30 KB: far more than the pipe holds
    for _ in range(50):
        server.change(U, [{"range": _r(0, 0, 0, 0), "text": "#"}])
    assert time.monotonic() - began < 1
    process = server._run.process
    began = time.monotonic()
    server.stop()
    assert time.monotonic() - began < 3
    assert process.poll() is not None


def test_ensure_restarts_only_when_the_environment_changed(tmp_path, quick):
    """Final review Important 2: every Run syncs; only a sync that changed things restarts."""
    server, _ = _server(tmp_path)
    try:
        server.ensure("v1")
        _ready(server)
        first = server._run.process
        server.ensure("v1")
        assert server._run.process is first
        server.ensure("v2")
        _ready(server)
        assert server._run.process is not first and first.poll() is not None
        server.stop()
        server.ensure("v2")  # stopped (or given up): a sync starts it again
        _ready(server)
    finally:
        server.stop()


# Diagnostics (spec 2026-12-13-diagnostics)


def test_notifications_reach_on_notification(tmp_path):
    seen: list = []
    server, _ = _server(tmp_path, on_notification=lambda m, p: seen.append((m, p)))
    server.start()
    try:
        params = {"uri": U, "diagnostics": []}
        assert server.request("test/publish", params).result(5) is None
        assert _wait(lambda: ("textDocument/publishDiagnostics", params) in seen)
    finally:
        server.stop()


def test_a_server_that_is_gone_says_nothing(tmp_path, quick):
    seen: list = []
    server, _ = _server(tmp_path, on_notification=lambda m, p: seen.append(m))
    server.start()
    _ready(server)
    old = server._run
    server.stop()
    old.endpoint._dispatcher["textDocument/publishDiagnostics"]({})
    assert seen == []


def test_giving_up_leaves_a_newer_server_alone(tmp_path, quick):
    status: list[str] = []
    server, _ = _server(tmp_path, on_status=status.append)
    server.start()
    old = server._run
    server.start()
    try:
        server._give_up(old, ValueError("late"))
        assert server.is_running() and status == []
    finally:
        server.stop()


def test_stop_during_a_restart_wins(tmp_path, quick):
    """Closing the Studio while start() still waits for the old server to end."""
    server, _ = _server(tmp_path)
    server.start()
    _ready(server)
    server.on_reset = lambda: (setattr(server, "on_reset", lambda: None), server.stop())
    server.start()
    assert not server.is_running()


def test_a_late_crash_does_not_fail_the_requests_of_the_new_server(tmp_path, quick):
    server, _ = _server(tmp_path)
    server.start()
    _ready(server)
    old = server._run
    server.start()
    try:
        asked = server.request("test/hang", {})
        server._fail_pending(old)
        assert not asked.done()
    finally:
        server.stop()


def test_on_reset_on_stop_and_crash(tmp_path, quick):
    events: list[str] = []
    server, _ = _server(
        tmp_path,
        on_reset=lambda: events.append("reset"),
        on_status=lambda m: events.append("status"),
    )
    server.stop()  # nothing running: no reset
    assert events == []
    server.start()
    _ready(server)
    server.request("test/crash", {})
    assert _wait(lambda: "status" in events)
    assert events[:2] == ["reset", "status"]
    assert _wait(server.is_running)  # restarted
    _ready(server)
    events.clear()
    server.stop()
    assert events == ["reset"]


def test_diagnostics_latency(tmp_path):
    """RNF-005 (§19.4): diagnostics at most 1 s after the last edit, in 95% of the edits."""
    published: list[tuple[float, list]] = []
    arrived = threading.Event()

    def note(method, params):
        if method == "textDocument/publishDiagnostics" and params["uri"] == uri:
            published.append((time.monotonic(), params["diagnostics"]))
            arrived.set()

    uri = (tmp_path / "m.py").as_uri()
    server = LanguageServer(tmp_path, Path(sys.executable), on_notification=note)
    server.start()
    try:
        server.open(uri, "x = 1\n")
        assert arrived.wait(30)
        times = []
        for i in range(20):
            broken = i % 2 == 0
            published.clear()
            began = time.monotonic()
            server.change(uri, [{"text": "x = 1\nprint(y)\n" if broken else "x = 1\n"}])

            def expected(broken=broken):
                for at, diagnostics in published:
                    names = [d["message"] for d in diagnostics]
                    if broken and "undefined name 'y'" in names or not broken and not names:
                        return at
                return None

            assert _wait(lambda: expected() is not None, timeout=10)
            times.append(expected() - began)
            time.sleep(1.2)
        assert sorted(times)[18] <= 1.0, times
    finally:
        server.stop()


# Warm-up and a failed initialize (spec 2026-12-14-autocomplete)


def test_warm_up_opens_asks_and_closes(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        uri = (tmp_path / lsp.WARMUP_NAME).as_uri()

        def warm():
            return [m for m in _raw(log) if _uri(m) == uri]

        assert _wait(
            lambda: (
                [m["method"] for m in warm()]
                == ["textDocument/didOpen", "textDocument/completion", "textDocument/didClose"]
            )
        )
        assert warm()[0]["params"]["textDocument"]["text"] == "import os\nos."
        assert warm()[1]["params"]["position"] == {"line": 1, "character": 3}
        assert server.text(uri) is None
        assert not (tmp_path / lsp.WARMUP_NAME).exists()
    finally:
        server.stop()


def test_failed_initialize_gives_up(tmp_path, quick):
    status: list[str] = []
    server, log = _server(tmp_path, "--fail-init", on_status=status.append)
    server.start()
    with pytest.raises(lsp.ServerStopped):
        server.request("test/echo", {}).result(5)  # queued before ready
    assert _wait(lambda: status)
    assert status[0].startswith(TEXT["lsp_gave_up"]) and "init failed" in status[0]
    time.sleep(0.3)  # several RESTART_DELAYs: no restart
    assert not server.is_running()
    assert _methods(log).count("initialize") == 1


def test_environment_is_what_ensure_started_with(tmp_path, quick):
    server, _ = _server(tmp_path)
    assert server.environment is None
    server.ensure(("a",))
    try:
        assert server.environment == ("a",)
    finally:
        server.stop()


FORM_UI = """from pydei.runtime import Form
from pydei.runtime.components import Label, TextField


class FUI(Form):
    status: Label
    name: TextField
"""

FORM = """from .f_ui import FUI


class F(FUI):
    def on_click(self, e):
        {}"""


def test_completion_latency(tmp_path):
    """RNF-004 (§19.4): completion within 500 ms in 95% of requests, after the warm-up."""
    forms = tmp_path / "src" / "forms"
    forms.mkdir(parents=True)
    (forms / "f_ui.py").write_text(FORM_UI, encoding="utf-8")
    path = forms / "f.py"
    path.write_text(FORM.format("self."), encoding="utf-8")
    uri = path.as_uri()
    server = LanguageServer(tmp_path, Path(sys.executable))
    server.start()

    def complete(tail: str, timeout: float) -> tuple[float, list[str]]:
        text = FORM.format(tail)
        server.change(uri, [{"text": text}])
        lines = text.split("\n")
        position = {"line": len(lines) - 1, "character": len(lines[-1])}
        params = {"textDocument": {"uri": uri}, "position": position}
        began = time.monotonic()
        result = server.request("textDocument/completion", params).result(timeout)
        took = time.monotonic() - began
        items = result["items"] if isinstance(result, dict) else result
        return took, [item["label"] for item in items]

    try:
        server.open(uri, FORM.format("self."))
        cases = [("self.", "status"), ("self.status.", "value")]
        for tail, _ in cases:
            complete(tail, 60)  # Jedi loads the modules once
        times = []
        for i in range(20):
            tail, expected = cases[i % 2]
            took, labels = complete(tail, 10)
            assert expected in labels, (tail, labels)
            times.append(took)
        assert sorted(times)[18] <= 0.5, times
    finally:
        server.stop()


def test_real_pylsp_finds_component_definition(tmp_path):
    forms = tmp_path / "src" / "forms"
    forms.mkdir(parents=True)
    target = forms / "f_ui.py"
    target.write_text(FORM_UI, encoding="utf-8")
    path, text = forms / "f.py", FORM.format("self.status")
    path.write_text(text, encoding="utf-8")
    server = LanguageServer(tmp_path, Path(sys.executable))
    server.start()
    try:
        server.open(path.as_uri(), text)
        lines = text.split("\n")
        position = {"line": len(lines) - 1, "character": len(lines[-1]) - 1}
        params = {"textDocument": {"uri": path.as_uri()}, "position": position}
        [found] = server.request("textDocument/definition", params).result(60)
    finally:
        server.stop()
    assert uri_path(found["uri"]) == target
    line = FORM_UI.split("\n").index("    status: Label")
    assert found["range"]["start"] == {"line": line, "character": 4}
