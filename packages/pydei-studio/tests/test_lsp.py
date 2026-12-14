"""Language server client (spec 2026-12-13-language-server-client)."""

import json
import os
import sys
import time
from pathlib import Path

from pydei.studio.lsp import LanguageServer, apply_changes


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


def _messages(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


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
        config = _of(log, "workspace/didChangeConfiguration")[0]
        jedi = {"environment": str(Path("C:/venv/python.exe"))}
        assert config == {"settings": {"pylsp": {"plugins": {"jedi": jedi}}}}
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
