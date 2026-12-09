import asyncio
import json

from pydei.editor import CodeEditor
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


def test_get_value_invokes_request(monkeypatch):
    ed, calls = CodeEditor(), []
    monkeypatch.setattr(ed, "_invoke_method", _fake_invoke(calls, json.dumps("abc")))
    assert asyncio.run(ed.get_value()) == "abc"
    name, arguments = calls[0]
    assert name == "request"
    assert json.loads(arguments["json"])["op"] == "get_value"


def test_set_value_posts_message(monkeypatch):
    ed, calls = CodeEditor(), []
    monkeypatch.setattr(ed, "_invoke_method", _fake_invoke(calls))
    asyncio.run(ed.set_value("x"))
    name, arguments = calls[0]
    assert name == "post"
    assert json.loads(arguments["json"]) == {"type": "set_value", "text": "x"}
