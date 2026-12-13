"""Monaco code editor as a Flet control (Dart side: flutter/pydei_editor)."""

import json
from dataclasses import field
from typing import Any

import flet as ft

from pydei.editor.client import MONACO_DIR, WEB_DIR

_LANGUAGES = {
    ".py": "python",
    ".pyw": "python",
    ".toml": "ini",  # Monaco has no TOML
    ".json": "json",
    ".pydeiform": "json",
    ".md": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".html": "html",
    ".css": "css",
    ".js": "javascript",
}


def language_for(name: str) -> str:
    """Monaco language id for a file name."""
    dot = name.rfind(".")
    return _LANGUAGES.get(name[dot:].lower(), "plaintext") if dot >= 0 else "plaintext"


@ft.control("PydeiCodeEditor")
class CodeEditor(ft.LayoutControl):
    """Event `data` is always a JSON string: `on_change` {"version"}, `on_shortcut` {"key"}."""

    value: str = ""
    language: str = "python"
    dark: bool = True
    read_only: bool = False
    shortcuts: list[str] = field(default_factory=list)
    aria_label: str = "Code editor"
    web_dir: str = ""
    monaco_dir: str = ""
    on_ready: ft.ControlEventHandler["CodeEditor"] | None = None
    on_change: ft.ControlEventHandler["CodeEditor"] | None = None
    on_shortcut: ft.ControlEventHandler["CodeEditor"] | None = None

    def init(self) -> None:
        self.web_dir = self.web_dir or str(WEB_DIR)
        self.monaco_dir = self.monaco_dir or str(MONACO_DIR)

    async def _post(self, message: dict[str, Any]) -> None:
        await self._invoke_method("post", arguments={"json": json.dumps(message)})

    async def _request(self, op: str, **args: Any) -> Any:
        reply = await self._invoke_method(
            "request", arguments={"json": json.dumps({"op": op, **args})}, timeout=30
        )
        return json.loads(reply) if reply else None

    async def get_value(self) -> str:
        return await self._request("get_value")

    async def set_value(self, text: str) -> None:
        await self._post({"type": "set_value", "text": text})

    async def focus(self) -> None:
        await self._invoke_method("focus")
