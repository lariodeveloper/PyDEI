import asyncio
import json

import pytest

from pydei.editor import CodeEditor, language_for
from pydei.editor.client import MONACO_DIR, WEB_DIR


def _fake_invoke(calls: list, result=None):
    async def invoke(name, arguments=None, timeout=None):
        calls.append((name, arguments))
        return result

    return invoke


def test_defaults_fill_asset_dirs():
    ed = CodeEditor()
    assert ed.web_dir == str(WEB_DIR)
    assert ed.monaco_dir == str(MONACO_DIR)
    assert ed.aria_label == "Code editor"


def _posted(monkeypatch, call):
    ed, calls = CodeEditor(), []
    monkeypatch.setattr(ed, "_invoke_method", _fake_invoke(calls))
    asyncio.run(call(ed))
    name, arguments = calls[0]
    assert name == "post"
    return json.loads(arguments["json"])


def test_open_document(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.open_document("file:///a.py", "x", "python", True))
    assert msg == {
        "type": "open",
        "uri": "file:///a.py",
        "text": "x",
        "language": "python",
        "read_only": True,
    }


def test_show_document(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.show_document("file:///a.py"))
    assert msg == {"type": "show", "uri": "file:///a.py"}


def test_set_breakpoints(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.set_breakpoints("file:///a.py", [2, 5]))
    assert msg == {"type": "breakpoints", "uri": "file:///a.py", "lines": [2, 5]}
    msg = _posted(monkeypatch, lambda ed: ed.set_breakpoints("file:///a.py", None))
    assert msg["lines"] is None


def test_toggle_breakpoint(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.toggle_breakpoint())
    assert msg == {"type": "toggle_breakpoint"}


def test_set_current_line(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.set_current_line("file:///a.py", 3))
    assert msg == {"type": "current_line", "uri": "file:///a.py", "line": 3, "message": None}
    msg = _posted(monkeypatch, lambda ed: ed.set_current_line("file:///a.py", 3, "KeyError"))
    assert msg["message"] == "KeyError"
    msg = _posted(monkeypatch, lambda ed: ed.set_current_line(None))
    assert msg["uri"] is None


def test_get_position(monkeypatch):
    asked = []

    async def invoke(self, name, arguments=None, timeout=None):
        asked.append((name, json.loads(arguments["json"])))
        return '{"uri": "file:///a.py", "line": 3, "column": 5}'

    monkeypatch.setattr(CodeEditor, "_invoke_method", invoke)
    position = asyncio.run(CodeEditor().get_position())
    assert position == {"uri": "file:///a.py", "line": 3, "column": 5}
    assert asked == [("request", {"op": "position"})]


def test_announce(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.announce("Breakpoint added"))
    assert msg == {"type": "announce", "text": "Breakpoint added"}


def test_close_document(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.close_document("file:///a.py"))
    assert msg == {"type": "close", "uri": "file:///a.py"}


def test_replace_text(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.replace_text("file:///a.py", "y"))
    assert msg == {"type": "replace", "uri": "file:///a.py", "text": "y"}


def test_mark_saved(monkeypatch):
    msg = _posted(monkeypatch, lambda ed: ed.mark_saved("file:///a.py"))
    assert msg == {"type": "saved", "uri": "file:///a.py"}


def test_rename_document(monkeypatch):
    msg = _posted(
        monkeypatch, lambda ed: ed.rename_document("file:///a.py", "file:///b.md", "markdown")
    )
    assert msg == {
        "type": "rename",
        "old_uri": "file:///a.py",
        "new_uri": "file:///b.md",
        "language": "markdown",
    }


def test_get_text_requests_with_uri(monkeypatch):
    ed, calls = CodeEditor(), []
    monkeypatch.setattr(ed, "_invoke_method", _fake_invoke(calls, json.dumps("abc")))
    assert asyncio.run(ed.get_text("file:///a.py")) == "abc"
    name, arguments = calls[0]
    assert name == "request"
    assert json.loads(arguments["json"]) == {"op": "get_text", "uri": "file:///a.py"}


def test_no_value_api_left():
    for name in ("value", "language", "read_only", "get_value", "set_value"):
        assert not hasattr(CodeEditor(), name), name


@pytest.mark.parametrize(
    "name, language",
    [
        ("main.py", "python"),
        ("tool.pyw", "python"),
        ("builtins.pyi", "python"),
        ("pyproject.toml", "ini"),
        ("data.json", "json"),
        ("x.pydeiform", "json"),
        ("README.MD", "markdown"),
        ("ci.yaml", "yaml"),
        ("ci.yml", "yaml"),
        ("page.html", "html"),
        ("site.css", "css"),
        ("app.js", "javascript"),
        ("notes.txt", "plaintext"),
        ("Makefile", "plaintext"),
    ],
)
def test_language_for(name, language):
    assert language_for(name) == language


def test_reveal_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.reveal("file:///a.py", 3, 5, 2))
    assert sent == {"type": "reveal", "uri": "file:///a.py", "line": 3, "column": 5, "length": 2}


def test_run_action_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.run_action("actions.find"))
    assert sent == {"type": "action", "id": "actions.find"}


def test_insert_text_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.insert_text("file:///a.py", 4, "x\n"))
    assert sent == {"type": "insert", "uri": "file:///a.py", "line": 4, "text": "x\n"}


def test_on_edit_is_declared():
    def handler(e): ...

    assert CodeEditor(on_edit=handler).on_edit is handler
    assert "on_edit" in CodeEditor.__doc__


def test_set_markers_posts(monkeypatch):
    diag = {
        "range": {"start": {"line": 1, "character": 6}, "end": {"line": 1, "character": 7}},
        "severity": 1,
        "message": "undefined name 'y'",
        "source": "pyflakes",
    }
    msg = _posted(monkeypatch, lambda ed: ed.set_markers("file:///a.py", [diag]))
    assert msg == {"type": "markers", "uri": "file:///a.py", "markers": [diag]}


def test_answer_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.answer(7, [{"label": "status"}]))
    assert sent == {"type": "answer", "id": 7, "result": [{"label": "status"}]}


def test_on_complete_and_on_resolve_are_declared():
    def handler(e): ...

    editor = CodeEditor(on_complete=handler, on_resolve=handler)
    assert editor.on_complete is handler and editor.on_resolve is handler
    assert "on_complete" in CodeEditor.__doc__ and "on_resolve" in CodeEditor.__doc__


def test_on_definition_and_on_goto_are_declared():
    def handler(e): ...

    editor = CodeEditor(on_definition=handler, on_goto=handler)
    assert editor.on_definition is handler and editor.on_goto is handler
    assert "on_definition" in CodeEditor.__doc__ and "on_goto" in CodeEditor.__doc__


def test_edit_text_posts(monkeypatch):
    edits = [{"line": 1, "column": 2, "length": 3, "text": "x"}]
    sent = _posted(monkeypatch, lambda ed: ed.edit_text("file:///a.py", edits))
    assert sent == {"type": "edits", "uri": "file:///a.py", "edits": edits}


def test_focus_before_the_page_is_ready_does_nothing(monkeypatch):
    async def invoke(self, name, *args):
        raise RuntimeError("Bad state: WebviewController is not initialized")

    monkeypatch.setattr(CodeEditor, "_invoke_method", invoke)
    asyncio.run(CodeEditor().focus())
